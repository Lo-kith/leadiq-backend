"""
Revenue Reconciliation Engine.

Identifies differences between sales opportunity revenue (Closed Won) and
Finance's activated order revenue using raw SQL JOINs and aggregation.

All calculations are performed in SQL — no Python-side filtering of row
data. Results are persisted to the reconciliation_audit_log table for
auditability.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.reconciliation import ReconciliationAuditLog
from app.schemas.reconciliation import (
    ClosedWonRevenue,
    ActivatedOrderRevenue,
    ClosedWonWithoutOrder,
    RejectedOrDraftQuote,
    DuplicateOrderReference,
    RevenueDiscrepancy,
    ReconciliationResult,
)

# ---------------------------------------------------------------------------
# SQL queries — executed directly against SQLite. No Python filtering.
# ---------------------------------------------------------------------------

SQL_CLOSED_WON_REVENUE = """
    SELECT
        COALESCE(SUM(amount), 0) AS total_opportunity_revenue,
        COUNT(*) AS opportunity_count
    FROM opportunities
    WHERE stage = 'closed_won'
"""

SQL_ACTIVATED_ORDER_REVENUE = """
    SELECT
        COALESCE(SUM(aq.net_price), 0) AS total_order_revenue,
        COUNT(*) AS order_count
    FROM (
        SELECT DISTINCT q.quote_id, q.net_price
        FROM quotes q
        INNER JOIN orders o ON q.quote_id = o.quote_id
        WHERE o.status = 'completed'
    ) aq
"""

SQL_CLOSED_WON_WITHOUT_ORDERS = """
    SELECT
        o.opp_id,
        o.account,
        o.lead_id,
        o.stage,
        o.amount,
        o.owner
    FROM opportunities o
    LEFT JOIN quotes q ON o.opp_id = q.opp_id
    LEFT JOIN orders ord ON q.quote_id = ord.quote_id
    WHERE o.stage = 'closed_won'
      AND ord.order_id IS NULL
"""

SQL_REJECTED_OR_DRAFT_QUOTES = """
    SELECT
        quote_id,
        opp_id,
        list_price,
        discount_pct,
        net_price,
        status
    FROM quotes
    WHERE status IN ('rejected', 'draft')
"""

SQL_DUPLICATE_ORDER_REFERENCES = """
    SELECT
        quote_id,
        COUNT(*) AS order_count
    FROM orders
    GROUP BY quote_id
    HAVING COUNT(*) > 1
"""

SQL_REVENUE_DISCREPANCIES = """
    WITH activated_quotes AS (
        SELECT DISTINCT q.opp_id, q.quote_id, q.net_price
        FROM quotes q
        INNER JOIN orders o ON q.quote_id = o.quote_id
        WHERE o.status = 'completed'
    )
    SELECT
        o.opp_id,
        o.amount AS opportunity_amount,
        COALESCE(SUM(aq.net_price), 0) AS activated_order_revenue,
        (o.amount - COALESCE(SUM(aq.net_price), 0)) AS discrepancy_amount
    FROM opportunities o
    LEFT JOIN activated_quotes aq ON o.opp_id = aq.opp_id
    WHERE o.stage = 'closed_won'
    GROUP BY o.opp_id, o.amount
    HAVING o.amount <> COALESCE(SUM(aq.net_price), 0)
"""


class ReconciliationService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _execute_query(self, sql: str) -> List[Dict[str, Any]]:
        """Execute a raw SQL query and return rows as dictionaries."""
        result = self.db.execute(text(sql))
        return [dict(row._mapping) for row in result.fetchall()]

    def _log_audit_entry(
        self,
        run_id: str,
        check_type: str,
        entity_type: str,
        entity_id: int,
        description: str,
        expected_amount: Optional[float] = None,
        actual_amount: Optional[float] = None,
        discrepancy_amount: Optional[float] = None,
    ) -> None:
        """Persist a single reconciliation finding to the audit log."""
        entry = ReconciliationAuditLog(
            run_id=run_id,
            check_type=check_type,
            entity_type=entity_type,
            entity_id=entity_id,
            description=description,
            expected_amount=expected_amount,
            actual_amount=actual_amount,
            discrepancy_amount=discrepancy_amount,
        )
        self.db.add(entry)

    def run_reconciliation(
        self, run_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Execute the full reconciliation engine.

        Runs every check in SQL, logs all findings to the audit table, and
        returns an aggregated result. The database transaction is committed
        only after all audit entries are written.
        """
        if run_id is None:
            run_id = f"rec_{uuid.uuid4().hex[:12]}"

        # 1. Closed Won opportunity revenue
        closed_won_rows = self._execute_query(SQL_CLOSED_WON_REVENUE)
        closed_won = ClosedWonRevenue(
            total_opportunity_revenue=float(
                closed_won_rows[0]["total_opportunity_revenue"]
            ),
            opportunity_count=int(closed_won_rows[0]["opportunity_count"]),
        )

        self._log_audit_entry(
            run_id=run_id,
            check_type="closed_won_revenue",
            entity_type="system",
            entity_id=0,
            description=(
                f"Total Closed Won opportunity revenue: "
                f"{closed_won.total_opportunity_revenue} "
                f"({closed_won.opportunity_count} opportunities)"
            ),
            expected_amount=closed_won.total_opportunity_revenue,
        )

        # 2. Activated order revenue
        activated_rows = self._execute_query(SQL_ACTIVATED_ORDER_REVENUE)
        activated = ActivatedOrderRevenue(
            total_order_revenue=float(activated_rows[0]["total_order_revenue"]),
            order_count=int(activated_rows[0]["order_count"]),
        )

        self._log_audit_entry(
            run_id=run_id,
            check_type="activated_order_revenue",
            entity_type="system",
            entity_id=0,
            description=(
                f"Total activated order revenue: "
                f"{activated.total_order_revenue} "
                f"({activated.order_count} orders)"
            ),
            actual_amount=activated.total_order_revenue,
        )

        # 3. Closed Won opportunities without orders
        cw_no_order_rows = self._execute_query(SQL_CLOSED_WON_WITHOUT_ORDERS)
        closed_won_without_orders: List[ClosedWonWithoutOrder] = []
        for row in cw_no_order_rows:
            item = ClosedWonWithoutOrder(
                opp_id=int(row["opp_id"]),
                account=int(row["account"]),
                lead_id=int(row["lead_id"]),
                stage=str(row["stage"]),
                amount=float(row["amount"]),
                owner=str(row["owner"]),
            )
            closed_won_without_orders.append(item)
            self._log_audit_entry(
                run_id=run_id,
                check_type="closed_won_without_order",
                entity_type="opportunity",
                entity_id=item.opp_id,
                description=(
                    f"Closed Won opportunity has no associated order. "
                    f"Opportunity amount: {item.amount}"
                ),
                expected_amount=item.amount,
                actual_amount=0.0,
                discrepancy_amount=item.amount,
            )

        # 4. Rejected and draft quotations
        rej_draft_rows = self._execute_query(SQL_REJECTED_OR_DRAFT_QUOTES)
        rejected_or_draft_quotes: List[RejectedOrDraftQuote] = []
        for row in rej_draft_rows:
            item = RejectedOrDraftQuote(
                quote_id=int(row["quote_id"]),
                opp_id=int(row["opp_id"]),
                list_price=float(row["list_price"]),
                discount_pct=float(row["discount_pct"]),
                net_price=float(row["net_price"]),
                status=str(row["status"]),
            )
            rejected_or_draft_quotes.append(item)
            self._log_audit_entry(
                run_id=run_id,
                check_type="rejected_or_draft_quotes",
                entity_type="quote",
                entity_id=item.quote_id,
                description=(
                    f"Quote is in '{item.status}' state and has not been "
                    f"converted to an activated order. Quote net price: "
                    f"{item.net_price}"
                ),
                expected_amount=None,
                actual_amount=item.net_price,
                discrepancy_amount=None,
            )

        # 5. Duplicate order references
        dup_rows = self._execute_query(SQL_DUPLICATE_ORDER_REFERENCES)
        duplicate_order_references: List[DuplicateOrderReference] = []
        for row in dup_rows:
            item = DuplicateOrderReference(
                quote_id=int(row["quote_id"]),
                order_count=int(row["order_count"]),
            )
            duplicate_order_references.append(item)
            self._log_audit_entry(
                run_id=run_id,
                check_type="duplicate_order_references",
                entity_type="quote",
                entity_id=item.quote_id,
                description=(
                    f"Quote has {item.order_count} associated orders "
                    f"(duplicate order reference)."
                ),
                expected_amount=None,
                actual_amount=float(item.order_count),
                discrepancy_amount=None,
            )

        # 6. Revenue discrepancies
        disc_rows = self._execute_query(SQL_REVENUE_DISCREPANCIES)
        revenue_discrepancies: List[RevenueDiscrepancy] = []
        for row in disc_rows:
            item = RevenueDiscrepancy(
                opp_id=int(row["opp_id"]),
                opportunity_amount=float(row["opportunity_amount"]),
                activated_order_revenue=float(
                    row["activated_order_revenue"]
                ),
                discrepancy_amount=float(row["discrepancy_amount"]),
            )
            revenue_discrepancies.append(item)
            self._log_audit_entry(
                run_id=run_id,
                check_type="revenue_discrepancy",
                entity_type="opportunity",
                entity_id=item.opp_id,
                description=(
                    f"Revenue mismatch for Closed Won opportunity. "
                    f"Opportunity amount: {item.opportunity_amount}, "
                    f"Activated order revenue: "
                    f"{item.activated_order_revenue}, "
                    f"Discrepancy: {item.discrepancy_amount}"
                ),
                expected_amount=item.opportunity_amount,
                actual_amount=item.activated_order_revenue,
                discrepancy_amount=item.discrepancy_amount,
            )

        # Commit all audit entries in one transaction
        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        result = ReconciliationResult(
            run_id=run_id,
            closed_won_revenue=closed_won,
            activated_order_revenue=activated,
            closed_won_without_orders=closed_won_without_orders,
            rejected_or_draft_quotes=rejected_or_draft_quotes,
            duplicate_order_references=duplicate_order_references,
            revenue_discrepancies=revenue_discrepancies,
            total_discrepancies=len(revenue_discrepancies)
            + len(closed_won_without_orders)
            + len(duplicate_order_references),
        )

        return {
            "run_id": run_id,
            "summary": result.model_dump(),
            "audit_entries_created": (
                len(closed_won_without_orders)
                + len(rejected_or_draft_quotes)
                + len(duplicate_order_references)
                + len(revenue_discrepancies)
            ),
        }

    def get_audit_log(
        self,
        skip: int = 0,
        limit: int = 100,
        run_id: Optional[str] = None,
        check_type: Optional[str] = None,
    ) -> List[ReconciliationAuditLog]:
        query = self.db.query(ReconciliationAuditLog)
        if run_id:
            query = query.filter(ReconciliationAuditLog.run_id == run_id)
        if check_type:
            query = query.filter(ReconciliationAuditLog.check_type == check_type)
        return query.offset(skip).limit(limit).all()


def get_reconciliation_service() -> ReconciliationService:
    """FastAPI dependency that provides a short-lived DB session."""
    db = SessionLocal()
    try:
        yield ReconciliationService(db=db)
    finally:
        db.close()
