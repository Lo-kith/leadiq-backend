"""
Database initialisation and seed script.

Creates all tables (via SQLAlchemy metadata) and inserts synthetic sample
data for development and testing. Safe to run multiple times — existing
data is preserved.
"""

from datetime import datetime, timedelta
import random

from app.database import SessionLocal, engine, Base
from app.models.lead import Lead
from app.models.opportunity import Opportunity
from app.models.quote import Quote
from app.models.order import Order
from app.models.customer_account import CustomerAccount
from app.models.classification import ClassificationResult
from app.models.reconciliation import ReconciliationAuditLog


def seed_data() -> None:
    """Create tables and insert sample data if tables are empty."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        # Skip seeding if leads already exist.
        if db.query(Lead).first():
            print("Seed data already present. Skipping.")
            return

        # --- Customer accounts ---
        accounts = [
            CustomerAccount(company="Acme Corp", owner="Sarah Johnson"),
            CustomerAccount(company="Globex Inc", owner="Michael Chen"),
            CustomerAccount(company="Stark Industries", owner="Tony Stark"),
            CustomerAccount(company="Wayne Enterprises", owner="Bruce Wayne"),
            CustomerAccount(company="Cyberdyne Systems", owner="Miles Dyson"),
            CustomerAccount(company="Hooli", owner="Gavin Belson"),
            CustomerAccount(company="Pied Piper", owner="Richard Hendricks"),
        ]
        db.add_all(accounts)
        db.commit()
        print(f"Created {len(accounts)} customer accounts.")

        # --- Leads ---
        countries = ["US", "UK", "CA", "DE", "FR", "AU", "IN"]
        sources = ["website", "referral", "cold_call", "linkedin", "campaign"]
        statuses = ["new", "contacted", "qualified", "disqualified"]

        leads = []
        for i in range(1, 21):
            leads.append(
                Lead(
                    name=f"Contact {i}",
                    email=f"contact{i}@example.com",
                    company=f"Company {i}",
                    country=random.choice(countries),
                    employees=random.randint(10, 500),
                    source=random.choice(sources),
                    status=random.choice(statuses),
                    created_date=datetime.utcnow()
                    - timedelta(days=random.randint(0, 90)),
                )
            )
        # Insert one deliberate duplicate email (different case) for demo purposes.
        leads.append(
            Lead(
                name="Duplicate Contact",
                email="CONTACT1@EXAMPLE.COM",  # same as contact 1, different case
                company="Dup Co",
                country="US",
                employees=50,
                source="referral",
                status="new",
                created_date=datetime.utcnow(),
            )
        )
        db.add_all(leads)
        db.commit()
        print(f"Created {len(leads)} leads.")

        # --- Opportunities ---
        account_ids = [a.account_id for a in accounts]
        lead_ids = [l.lead_id for l in db.query(Lead).all()]
        stages = [
            "prospecting",
            "qualification",
            "proposal",
            "negotiation",
            "closed_won",
            "closed_lost",
        ]
        owners = ["Alice", "Bob", "Carol", "David"]

        opportunities = []
        for i in range(1, 16):
            close_offset = (
                random.randint(1, 180) if random.random() > 0.3 else None
            )
            opportunities.append(
                Opportunity(
                    account=random.choice(account_ids),
                    lead_id=random.choice(lead_ids),
                    stage=random.choice(stages),
                    amount=random.randint(5_000, 500_000),
                    close_date=(
                        datetime.utcnow() + timedelta(days=close_offset)
                        if close_offset
                        else None
                    ),
                    owner=random.choice(owners),
                )
            )
        db.add_all(opportunities)
        db.commit()
        print(f"Created {len(opportunities)} opportunities.")

        # --- Quotes ---
        opp_ids = [o.opp_id for o in db.query(Opportunity).all()]
        quote_statuses = ["draft", "sent", "accepted", "rejected"]

        quotes = []
        for i in range(1, 11):
            list_price = random.randint(10_000, 200_000)
            discount_pct = random.choice([0, 5, 10, 15, 20])
            net_price = int(list_price * (1 - discount_pct / 100))
            quotes.append(
                Quote(
                    opp_id=random.choice(opp_ids),
                    list_price=list_price,
                    discount_pct=discount_pct,
                    net_price=net_price,
                    status=random.choice(quote_statuses),
                )
            )
        db.add_all(quotes)
        db.commit()
        print(f"Created {len(quotes)} quotes.")

        # --- Orders (only for some quotes) ---
        quote_ids = [q.quote_id for q in db.query(Quote).all()]
        order_statuses = ["pending", "processing", "completed", "cancelled"]

        orders = []
        for i in range(1, 6):
            orders.append(
                Order(
                    quote_id=random.choice(quote_ids),
                    order_date=datetime.utcnow()
                    - timedelta(days=random.randint(0, 60)),
                    status=random.choice(order_statuses),
                )
            )
        db.add_all(orders)
        db.commit()
        print(f"Created {len(orders)} orders.")

        print("Database seeding complete.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_data()
