"""
FastAPI routes for the Quote resource.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.quote_service import (
    get_quote,
    get_quotes,
    create_quote,
    update_quote,
    delete_quote,
)
from app.schemas.quote import QuoteCreate, QuoteUpdate, QuoteResponse

router = APIRouter(prefix="/quotes", tags=["quotes"])


@router.get("/", response_model=List[QuoteResponse])
def list_quotes(
    skip: int = 0,
    limit: int = 100,
    opp_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List quotes with optional filtering by opportunity or status."""
    return get_quotes(db, skip=skip, limit=limit, opp_id=opp_id, status=status)


@router.get("/{quote_id}", response_model=QuoteResponse)
def read_quote(quote_id: int, db: Session = Depends(get_db)):
    """Retrieve a single quote by ID."""
    db_quote = get_quote(db, quote_id)
    if not db_quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    return db_quote


@router.post("/", response_model=QuoteResponse, status_code=status.HTTP_201_CREATED)
def create_new_quote(quote: QuoteCreate, db: Session = Depends(get_db)):
    """Create a new quote. net_price is derived from list_price/discount_pct."""
    try:
        return create_quote(db, quote)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{quote_id}", response_model=QuoteResponse)
def update_existing_quote(
    quote_id: int, quote: QuoteUpdate, db: Session = Depends(get_db)
):
    """Update an existing quote by ID."""
    try:
        db_quote = update_quote(db, quote_id, quote)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not db_quote:
        raise HTTPException(status_code=404, detail="Quote not found")
    return db_quote


@router.delete("/{quote_id}")
def delete_existing_quote(quote_id: int, db: Session = Depends(get_db)):
    """Delete a quote by ID (cascades to dependent orders)."""
    if not delete_quote(db, quote_id):
        raise HTTPException(status_code=404, detail="Quote not found")
    return {"detail": "Quote deleted"}
