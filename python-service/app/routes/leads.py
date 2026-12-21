"""
FastAPI routes for the Lead resource.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.lead_service import (
    get_lead,
    get_leads,
    create_lead,
    update_lead,
    delete_lead,
    find_duplicate_emails,
)
from app.schemas.lead import LeadCreate, LeadUpdate, LeadResponse

router = APIRouter(prefix="/leads", tags=["leads"])


@router.get("/", response_model=List[LeadResponse])
def list_leads(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    company: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List leads with optional filtering by status or company."""
    return get_leads(db, skip=skip, limit=limit, status=status, company=company)


@router.get("/{lead_id}", response_model=LeadResponse)
def read_lead(lead_id: int, db: Session = Depends(get_db)):
    """Retrieve a single lead by ID."""
    db_lead = get_lead(db, lead_id)
    if not db_lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return db_lead


@router.post("/", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
def create_new_lead(lead: LeadCreate, db: Session = Depends(get_db)):
    """Create a new lead. Email must be unique (case-insensitive)."""
    try:
        return create_lead(db, lead)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{lead_id}", response_model=LeadResponse)
def update_existing_lead(
    lead_id: int, lead: LeadUpdate, db: Session = Depends(get_db)
):
    """Update an existing lead by ID."""
    try:
        db_lead = update_lead(db, lead_id, lead)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not db_lead:
        raise HTTPException(status_code=404, detail="Lead not found")
    return db_lead


@router.delete("/{lead_id}")
def delete_existing_lead(lead_id: int, db: Session = Depends(get_db)):
    """Delete a lead by ID (cascades to dependent opportunities)."""
    if not delete_lead(db, lead_id):
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"detail": "Lead deleted"}


@router.get("/duplicates/emails")
def list_duplicate_emails(db: Session = Depends(get_db)):
    """
    Return email addresses (case-insensitive) that are duplicated across leads.

    Backed by a real SQL GROUP BY / COUNT / LOWER() query.
    """
    return find_duplicate_emails(db)
