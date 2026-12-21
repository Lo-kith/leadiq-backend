"""
FastAPI routes for the Opportunity resource.
"""

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.opportunity_service import (
    get_opportunity,
    get_opportunities,
    create_opportunity,
    update_opportunity,
    delete_opportunity,
)
from app.schemas.opportunity import (
    OpportunityCreate,
    OpportunityUpdate,
    OpportunityResponse,
)

router = APIRouter(prefix="/opportunities", tags=["opportunities"])


@router.get("/", response_model=List[OpportunityResponse])
def list_opportunities(
    skip: int = 0,
    limit: int = 100,
    stage: Optional[str] = None,
    account_id: Optional[int] = None,
    lead_id: Optional[int] = None,
    db: Session = Depends(get_db),
):
    """List opportunities with optional filtering."""
    return get_opportunities(
        db,
        skip=skip,
        limit=limit,
        stage=stage,
        account_id=account_id,
        lead_id=lead_id,
    )


@router.get("/{opp_id}", response_model=OpportunityResponse)
def read_opportunity(opp_id: int, db: Session = Depends(get_db)):
    """Retrieve a single opportunity by ID."""
    db_opp = get_opportunity(db, opp_id)
    if not db_opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return db_opp


@router.post(
    "/", response_model=OpportunityResponse, status_code=status.HTTP_201_CREATED
)
def create_new_opportunity(
    opportunity: OpportunityCreate, db: Session = Depends(get_db)
):
    """Create a new opportunity. Referenced lead and account must exist."""
    try:
        return create_opportunity(db, opportunity)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{opp_id}", response_model=OpportunityResponse)
def update_existing_opportunity(
    opp_id: int,
    opportunity: OpportunityUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing opportunity by ID."""
    try:
        db_opp = update_opportunity(db, opp_id, opportunity)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not db_opp:
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return db_opp


@router.delete("/{opp_id}")
def delete_existing_opportunity(opp_id: int, db: Session = Depends(get_db)):
    """Delete an opportunity by ID (cascades to dependent quotes/orders)."""
    if not delete_opportunity(db, opp_id):
        raise HTTPException(status_code=404, detail="Opportunity not found")
    return {"detail": "Opportunity deleted"}
