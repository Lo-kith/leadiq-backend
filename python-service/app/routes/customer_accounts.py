"""
FastAPI routes for the CustomerAccount resource.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.customer_account_service import (
    get_account,
    get_accounts,
    create_account,
    update_account,
    delete_account,
)
from app.schemas.customer_account import (
    CustomerAccountCreate,
    CustomerAccountUpdate,
    CustomerAccountResponse,
)

router = APIRouter(prefix="/customer-accounts", tags=["customer-accounts"])


@router.get("/", response_model=List[CustomerAccountResponse])
def list_accounts(
    skip: int = 0, limit: int = 100, db: Session = Depends(get_db)
):
    """List customer accounts."""
    return get_accounts(db, skip=skip, limit=limit)


@router.get("/{account_id}", response_model=CustomerAccountResponse)
def read_account(account_id: int, db: Session = Depends(get_db)):
    """Retrieve a single customer account by ID."""
    db_account = get_account(db, account_id)
    if not db_account:
        raise HTTPException(status_code=404, detail="Customer account not found")
    return db_account


@router.post(
    "/", response_model=CustomerAccountResponse, status_code=status.HTTP_201_CREATED
)
def create_new_account(
    account: CustomerAccountCreate, db: Session = Depends(get_db)
):
    """Create a new customer account. Company name must be unique."""
    try:
        return create_account(db, account)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{account_id}", response_model=CustomerAccountResponse)
def update_existing_account(
    account_id: int,
    account: CustomerAccountUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing customer account by ID."""
    try:
        db_account = update_account(db, account_id, account)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not db_account:
        raise HTTPException(status_code=404, detail="Customer account not found")
    return db_account


@router.delete("/{account_id}")
def delete_existing_account(account_id: int, db: Session = Depends(get_db)):
    """Delete a customer account by ID (cascades to dependent opportunities)."""
    if not delete_account(db, account_id):
        raise HTTPException(status_code=404, detail="Customer account not found")
    return {"detail": "Customer account deleted"}
