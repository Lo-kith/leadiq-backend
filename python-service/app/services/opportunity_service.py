"""
Business logic for the Opportunity resource.

Validates that referenced leads and customer accounts exist before creating
or updating an opportunity. Runs inside a SQLAlchemy transaction.
"""

from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import exc as sa_exc

from app.models.opportunity import Opportunity
from app.models.lead import Lead
from app.models.customer_account import CustomerAccount
from app.schemas.opportunity import OpportunityCreate, OpportunityUpdate


def get_opportunity(db: Session, opp_id: int) -> Optional[Opportunity]:
    return db.query(Opportunity).filter(Opportunity.opp_id == opp_id).first()


def get_opportunities(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    stage: Optional[str] = None,
    account_id: Optional[int] = None,
    lead_id: Optional[int] = None,
) -> List[Opportunity]:
    query = db.query(Opportunity)
    if stage:
        query = query.filter(Opportunity.stage == stage)
    if account_id is not None:
        query = query.filter(Opportunity.account == account_id)
    if lead_id is not None:
        query = query.filter(Opportunity.lead_id == lead_id)
    return query.offset(skip).limit(limit).all()


def _validate_references(
    db: Session, lead_id: int, account_id: int
) -> None:
    """Ensure the referenced lead and account exist."""
    if not db.query(Lead).filter(Lead.lead_id == lead_id).first():
        raise ValueError(f"Lead with lead_id={lead_id} does not exist.")
    if not (
        db.query(CustomerAccount)
        .filter(CustomerAccount.account_id == account_id)
        .first()
    ):
        raise ValueError(
            f"Customer account with account_id={account_id} does not exist."
        )


def create_opportunity(
    db: Session, opportunity: OpportunityCreate
) -> Opportunity:
    _validate_references(db, opportunity.lead_id, opportunity.account)

    db_opp = Opportunity(**opportunity.model_dump())
    db.add(db_opp)
    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError(
            "Failed to create opportunity: foreign key constraint violation."
        )
    db.refresh(db_opp)
    return db_opp


def update_opportunity(
    db: Session, opp_id: int, opportunity: OpportunityUpdate
) -> Optional[Opportunity]:
    db_opp = get_opportunity(db, opp_id)
    if not db_opp:
        return None

    update_data = opportunity.model_dump(exclude_unset=True)

    # Re-validate foreign keys if they are being changed.
    new_lead_id = update_data.get("lead_id", db_opp.lead_id)
    new_account_id = update_data.get("account", db_opp.account)
    if "lead_id" in update_data or "account" in update_data:
        _validate_references(db, new_lead_id, new_account_id)

    for field, value in update_data.items():
        setattr(db_opp, field, value)

    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError(
            "Failed to update opportunity: foreign key constraint violation."
        )
    db.refresh(db_opp)
    return db_opp


def delete_opportunity(db: Session, opp_id: int) -> bool:
    """Delete an opportunity and its dependent quotes/orders (cascade)."""
    db_opp = get_opportunity(db, opp_id)
    if not db_opp:
        return False
    db.delete(db_opp)
    db.commit()
    return True
