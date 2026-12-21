"""
FastAPI routes for the Order resource.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.order_service import (
    get_order,
    get_orders,
    create_order,
    update_order,
    delete_order,
)
from app.schemas.order import OrderCreate, OrderUpdate, OrderResponse

router = APIRouter(prefix="/orders", tags=["orders"])


@router.get("/", response_model=List[OrderResponse])
def list_orders(
    skip: int = 0,
    limit: int = 100,
    quote_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List orders with optional filtering by quote or status."""
    return get_orders(db, skip=skip, limit=limit, quote_id=quote_id, status=status)


@router.get("/{order_id}", response_model=OrderResponse)
def read_order(order_id: int, db: Session = Depends(get_db)):
    """Retrieve a single order by ID."""
    db_order = get_order(db, order_id)
    if not db_order:
        raise HTTPException(status_code=404, detail="Order not found")
    return db_order


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_new_order(order: OrderCreate, db: Session = Depends(get_db)):
    """Create a new order. Referenced quote must exist."""
    try:
        return create_order(db, order)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{order_id}", response_model=OrderResponse)
def update_existing_order(
    order_id: int, order: OrderUpdate, db: Session = Depends(get_db)
):
    """Update an existing order by ID."""
    try:
        db_order = update_order(db, order_id, order)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not db_order:
        raise HTTPException(status_code=404, detail="Order not found")
    return db_order


@router.delete("/{order_id}")
def delete_existing_order(order_id: int, db: Session = Depends(get_db)):
    """Delete an order by ID."""
    if not delete_order(db, order_id):
        raise HTTPException(status_code=404, detail="Order not found")
    return {"detail": "Order deleted"}
