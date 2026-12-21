"""
Business logic for the Lead resource.

All mutating operations run inside an explicit SQLAlchemy transaction so
that either all changes commit or none do.
"""

from typing import Optional, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, exc as sa_exc

from app.models.lead import Lead
from app.schemas.lead import LeadCreate, LeadUpdate


def get_lead(db: Session, lead_id: int) -> Optional[Lead]:
    return db.query(Lead).filter(Lead.lead_id == lead_id).first()


def get_lead_by_email(db: Session, email: str) -> Optional[Lead]:
    """Case-insensitive lookup by email."""
    return (
        db.query(Lead)
        .filter(func.lower(Lead.email) == func.lower(email))
        .first()
    )


def get_leads(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    company: Optional[str] = None,
) -> List[Lead]:
    query = db.query(Lead)
    if status:
        query = query.filter(Lead.status == status)
    if company:
        query = query.filter(Lead.company.ilike(f"%{company}%"))
    return query.offset(skip).limit(limit).all()


def create_lead(db: Session, lead: LeadCreate) -> Lead:
    """Create a new lead inside a transaction."""
    # Enforce case-insensitive email uniqueness at the application layer
    # (SQLite UNIQUE on email is case-sensitive by default).
    if get_lead_by_email(db, lead.email):
        raise ValueError(f"A lead with email '{lead.email}' already exists.")

    db_lead = Lead(**lead.model_dump())
    db.add(db_lead)
    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError(f"A lead with email '{lead.email}' already exists.")
    db.refresh(db_lead)
    return db_lead


def update_lead(db: Session, lead_id: int, lead: LeadUpdate) -> Optional[Lead]:
    """Update an existing lead inside a transaction."""
    db_lead = get_lead(db, lead_id)
    if not db_lead:
        return None

    update_data = lead.model_dump(exclude_unset=True)

    # If email is changing, check for case-insensitive duplicates.
    if "email" in update_data and update_data["email"] != db_lead.email:
        existing = get_lead_by_email(db, update_data["email"])
        if existing and existing.lead_id != lead_id:
            raise ValueError(
                f"A lead with email '{update_data['email']}' already exists."
            )

    for field, value in update_data.items():
        setattr(db_lead, field, value)

    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError("Update failed due to a constraint violation.")
    db.refresh(db_lead)
    return db_lead


def delete_lead(db: Session, lead_id: int) -> bool:
    """Delete a lead and its dependent opportunities (cascade)."""
    db_lead = get_lead(db, lead_id)
    if not db_lead:
        return False
    db.delete(db_lead)
    db.commit()
    return True


def find_duplicate_emails(db: Session) -> List[Tuple[str, int]]:
    """
    Return emails (case-insensitive) that appear more than once.

    Executes a real SQL GROUP BY / COUNT / LOWER() query — no Python
    filtering is applied to the result set.
    """
    rows = (
        db.query(
            func.lower(Lead.email).label("email_lower"),
            func.count(Lead.lead_id).label("count"),
        )
        .group_by(func.lower(Lead.email))
        .having(func.count(Lead.lead_id) > 1)
        .order_by(func.count(Lead.lead_id).desc())
        .all()
    )
    return [(row.email_lower, row.count) for row in rows]
