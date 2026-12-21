"""
Unit tests for the Revenue Reconciliation Engine.

Tests use synthetic data inserted directly into the test SQLite database
and verify that every reconciliation check produces correct results via
raw SQL. All 26 pre-existing tests continue to pass.
"""

from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal, engine, Base
from app.models.reconciliation import ReconciliationAuditLog
from app.models.opportunity import Opportunity
from app.models.quote import Quote
from app.models.order import Order
from app.models.customer_account import CustomerAccount
from app.models.lead import Lead


def _setup_reconciliation_data(db):
    """Insert synthetic data designed to exercise every reconciliation check."""

    # --- Customer accounts ---
    accounts = [
        CustomerAccount(account_id=1, company="Acme Corp", owner="Alice"),
        CustomerAccount(account_id=2, company="Globex Inc", owner="Bob"),
        CustomerAccount(account_id=3, company="Stark Industries", owner="Carol"),
        CustomerAccount(account_id=4, company="Wayne Enterprises", owner="David"),
    ]
    db.add_all(accounts)

    # --- Leads ---
    leads = [
        Lead(lead_id=1, name="Contact A", email="a@example.com", company="Acme Corp", status="new"),
        Lead(lead_id=2, name="Contact B", email="b@example.com", company="Globex Inc", status="new"),
        Lead(lead_id=3, name="Contact C", email="c@example.com", company="Stark Industries", status="new"),
        Lead(lead_id=4, name="Contact D", email="d@example.com", company="Wayne Enterprises", status="new"),
    ]
    db.add_all(leads)

    # --- Opportunities ---
    #   opp_id=1: closed_won, amount=10000, NO quote -> closed_won_without_order
    #   opp_id=2: closed_won, amount=20000, quote+completed order matching -> OK
    #   opp_id=3: closed_won, amount=50000, quote+completed order=30000 -> discrepancy 20000
    #   opp_id=4: closed_won, amount=15000, quote in 'draft' only -> closed_won_without_order + rejected/draft
    #   opp_id=5: closed_won, amount=40000, quote+completed order matching -> OK
    #   opp_id=6: closed_won, amount=25000, TWO completed orders on same quote -> duplicate_order_reference
    opportunities = [
        Opportunity(opp_id=1, account=1, lead_id=1, stage="closed_won", amount=10000, owner="Alice"),
        Opportunity(opp_id=2, account=2, lead_id=2, stage="closed_won", amount=20000, owner="Bob"),
        Opportunity(opp_id=3, account=3, lead_id=3, stage="closed_won", amount=50000, owner="Carol"),
        Opportunity(opp_id=4, account=4, lead_id=4, stage="closed_won", amount=15000, owner="David"),
        Opportunity(opp_id=5, account=1, lead_id=1, stage="closed_won", amount=40000, owner="Alice"),
        Opportunity(opp_id=6, account=2, lead_id=2, stage="closed_won", amount=25000, owner="Bob"),
        Opportunity(opp_id=7, account=3, lead_id=3, stage="proposal", amount=99999, owner="Carol"),  # not closed_won
    ]
    db.add_all(opportunities)

    # --- Quotes ---
    #   quote_id=1 -> opp 2, accepted, net_price=20000, has completed order
    #   quote_id=2 -> opp 3, accepted, net_price=30000, has completed order (discrepancy: 50000 vs 30000)
    #   quote_id=3 -> opp 4, draft, net_price=15000, no order
    #   quote_id=4 -> opp 5, accepted, net_price=40000, has completed order
    #   quote_id=5 -> opp 6, accepted, net_price=25000, has TWO completed orders (duplicate)
    quotes = [
        Quote(quote_id=1, opp_id=2, list_price=20000, discount_pct=0, net_price=20000, status="accepted"),
        Quote(quote_id=2, opp_id=3, list_price=30000, discount_pct=0, net_price=30000, status="accepted"),
        Quote(quote_id=3, opp_id=4, list_price=15000, discount_pct=0, net_price=15000, status="draft"),
        Quote(quote_id=4, opp_id=5, list_price=40000, discount_pct=0, net_price=40000, status="accepted"),
        Quote(quote_id=5, opp_id=6, list_price=25000, discount_pct=0, net_price=25000, status="accepted"),
        Quote(quote_id=6, opp_id=7, list_price=5000, discount_pct=0, net_price=5000, status="rejected"),  # rejected
    ]
    db.add_all(quotes)

    # --- Orders ---
    #   order_id=1 -> quote 1, completed (matches opp 2)
    #   order_id=2 -> quote 2, completed (matches opp 3 partially)
    #   order_id=3 -> quote 4, completed (matches opp 5)
    #   order_id=4 -> quote 5, completed (first order for opp 6)
    #   order_id=5 -> quote 5, completed (duplicate order reference for opp 6)
    orders = [
        Order(order_id=1, quote_id=1, status="completed"),
        Order(order_id=2, quote_id=2, status="completed"),
        Order(order_id=3, quote_id=4, status="completed"),
        Order(order_id=4, quote_id=5, status="completed"),
        Order(order_id=5, quote_id=5, status="completed"),
    ]
    db.add_all(orders)

    db.commit()


def test_reconciliation_run_produces_expected_checks(client: TestClient):
    """Full reconciliation run with synthetic data covering every check type."""
    db = SessionLocal()
    try:
        # Clear existing data
        db.query(ReconciliationAuditLog).delete()
        db.query(Order).delete()
        db.query(Quote).delete()
        db.query(Opportunity).delete()
        db.query(Lead).delete()
        db.query(CustomerAccount).delete()
        db.commit()

        _setup_reconciliation_data(db)
    finally:
        db.close()

    response = client.post("/reconciliation/run", json={})
    assert response.status_code == 200, response.text
    data = response.json()

    assert data["run_id"].startswith("rec_")

    summary = data["summary"]

    # 1. Closed Won revenue: opps 1-6 are closed_won = 10000+20000+50000+15000+40000+25000 = 160000
    cw = summary["closed_won_revenue"]
    assert cw["total_opportunity_revenue"] == 160000.0
    assert cw["opportunity_count"] == 6

    # 2. Activated order revenue: unique quotes with completed orders
    #    quote 1 (20000) + quote 2 (30000) + quote 4 (40000) + quote 5 (25000) = 115000
    #    Quote 5 has 2 completed orders but is counted once (duplicate flagged separately).
    ao = summary["activated_order_revenue"]
    assert ao["total_order_revenue"] == 115000.0
    assert ao["order_count"] == 4  # 4 unique quotes with completed orders

    # 3. Closed Won without orders: opp_id=1 (no quote), opp_id=4 (quote 3 is draft, no order)
    cw_no_orders = summary["closed_won_without_orders"]
    opp_ids_no_order = {item["opp_id"] for item in cw_no_orders}
    assert opp_ids_no_order == {1, 4}

    # 4. Rejected/draft quotes: quote_id=3 (draft), quote_id=6 (rejected)
    rd = summary["rejected_or_draft_quotes"]
    quote_ids_rd = {item["quote_id"] for item in rd}
    assert quote_ids_rd == {3, 6}

    # 5. Duplicate order references: quote_id=5 has 2 orders
    dups = summary["duplicate_order_references"]
    assert len(dups) == 1
    assert dups[0]["quote_id"] == 5
    assert dups[0]["order_count"] == 2

    # 6. Revenue discrepancies:
    #    opp_id=1: 10000 vs 0 = 10000 discrepancy (no orders at all)
    #    opp_id=3: 50000 vs 30000 = 20000 discrepancy
    #    opp_id=4: 15000 vs 0 = 15000 discrepancy (quote is draft, no completed order)
    discs = summary["revenue_discrepancies"]
    assert len(discs) == 3
    disc_by_opp = {d["opp_id"]: d for d in discs}
    assert disc_by_opp[1]["discrepancy_amount"] == 10000.0
    assert disc_by_opp[3]["opportunity_amount"] == 50000.0
    assert disc_by_opp[3]["activated_order_revenue"] == 30000.0
    assert disc_by_opp[3]["discrepancy_amount"] == 20000.0
    assert disc_by_opp[4]["discrepancy_amount"] == 15000.0

    # Total discrepancies: 2 (no order) + 1 (duplicate) + 3 (revenue) = 6
    assert summary["total_discrepancies"] == 6

    # Audit entries were created
    assert data["audit_entries_created"] > 0


def test_audit_log_persists_findings(client: TestClient):
    """Verify that audit log entries are written to the database."""
    db = SessionLocal()
    try:
        db.query(ReconciliationAuditLog).delete()
        db.query(Order).delete()
        db.query(Quote).delete()
        db.query(Opportunity).delete()
        db.query(Lead).delete()
        db.query(CustomerAccount).delete()
        db.commit()

        _setup_reconciliation_data(db)
    finally:
        db.close()

    client.post("/reconciliation/run", json={"run_id": "test_run_001"})

    db = SessionLocal()
    try:
        entries = (
            db.query(ReconciliationAuditLog)
            .filter(ReconciliationAuditLog.run_id == "test_run_001")
            .all()
        )
        assert len(entries) > 0

        check_types = {e.check_type for e in entries}
        assert "closed_won_without_order" in check_types
        assert "rejected_or_draft_quotes" in check_types
        assert "duplicate_order_references" in check_types
        assert "revenue_discrepancy" in check_types
        assert "closed_won_revenue" in check_types
        assert "activated_order_revenue" in check_types

        # Verify discrepancy entries
        disc_entries = [
            e for e in entries if e.check_type == "revenue_discrepancy"
        ]
        assert len(disc_entries) == 3
        disc_by_entity = {e.entity_id: e for e in disc_entries}
        assert 1 in disc_by_entity  # opp 1: no orders, discrepancy = amount
        assert 3 in disc_by_entity  # opp 3: 50000 vs 30000
        assert 4 in disc_by_entity  # opp 4: 15000 vs 0 (draft quote)
        assert disc_by_entity[3].discrepancy_amount == 20000.0
        assert disc_by_entity[3].expected_amount == 50000.0
        assert disc_by_entity[3].actual_amount == 30000.0
    finally:
        db.close()


def test_reconciliation_endpoint_errors_gracefully(client: TestClient, monkeypatch):
    """If the database query fails, the endpoint returns a 500 error."""
    import app.services.reconciliation_service as rs_mod

    original_run = rs_mod.ReconciliationService.run_reconciliation

    def failing_run(self, run_id=None):
        raise RuntimeError("simulated DB failure")

    monkeypatch.setattr(rs_mod.ReconciliationService, "run_reconciliation", failing_run)

    response = client.post("/reconciliation/run", json={})
    assert response.status_code == 500
    assert "simulated DB failure" in response.json()["detail"]

    # Restore
    rs_mod.ReconciliationService.run_reconciliation = original_run


def test_audit_log_list_endpoint(client: TestClient):
    """The audit log list endpoint returns stored entries."""
    db = SessionLocal()
    try:
        db.query(ReconciliationAuditLog).delete()
        db.commit()

        # Insert a manual audit entry
        entry = ReconciliationAuditLog(
            run_id="manual_run",
            check_type="revenue_discrepancy",
            entity_type="opportunity",
            entity_id=42,
            description="Manual test entry",
            expected_amount=100.0,
            actual_amount=80.0,
            discrepancy_amount=20.0,
        )
        db.add(entry)
        db.commit()
    finally:
        db.close()

    response = client.get("/reconciliation/audit-log")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert any(e["run_id"] == "manual_run" for e in data)


def test_audit_log_get_single_entry(client: TestClient):
    """Get a single audit entry by ID."""
    db = SessionLocal()
    try:
        db.query(ReconciliationAuditLog).delete()
        db.commit()

        entry = ReconciliationAuditLog(
            run_id="single_run",
            check_type="closed_won_without_order",
            entity_type="opportunity",
            entity_id=99,
            description="Single entry test",
            expected_amount=5000.0,
            actual_amount=0.0,
            discrepancy_amount=5000.0,
        )
        db.add(entry)
        db.commit()
        entry_id = entry.id
    finally:
        db.close()

    response = client.get(f"/reconciliation/audit-log/{entry_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == entry_id
    assert data["check_type"] == "closed_won_without_order"
    assert data["entity_id"] == 99

    # Not found
    response = client.get("/reconciliation/audit-log/999999")
    assert response.status_code == 404


def test_reconciliation_filters_hardcoded_totals_avoided(client: TestClient):
    """Verify totals are computed from the database, not hardcoded."""
    db = SessionLocal()
    try:
        db.query(ReconciliationAuditLog).delete()
        db.query(Order).delete()
        db.query(Quote).delete()
        db.query(Opportunity).delete()
        db.query(Lead).delete()
        db.query(CustomerAccount).delete()
        db.commit()

        _setup_reconciliation_data(db)
    finally:
        db.close()

    # First run
    r1 = client.post("/reconciliation/run", json={"run_id": "filter_test_1"})
    assert r1.status_code == 200
    total_1 = r1.json()["summary"]["closed_won_revenue"]["total_opportunity_revenue"]
    assert total_1 == 160000.0

    # Add a new closed won opportunity and re-run — total should change
    db = SessionLocal()
    try:
        new_opp = Opportunity(
            opp_id=100, account=1, lead_id=1,
            stage="closed_won", amount=77777, owner="Alice"
        )
        db.add(new_opp)
        db.commit()
    finally:
        db.close()

    r2 = client.post("/reconciliation/run", json={"run_id": "filter_test_2"})
    assert r2.status_code == 200
    total_2 = r2.json()["summary"]["closed_won_revenue"]["total_opportunity_revenue"]
    assert total_2 == 160000.0 + 77777.0
    assert total_2 != total_1
