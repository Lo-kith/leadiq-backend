"""
Business logic for the Order resource.

Validates that the referenced quote exists before creating an order.
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import exc as sa_exc

from app.models.order import Order
from app.models.quote import Quote
from app.schemas.order import OrderCreate, OrderUpdate


def get_order(db: Session, order_id: int) -> Optional[Order]:
    return db.query(Order).filter(Order.order_id == order_id).first()


def get_orders(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    quote_id: Optional[int] = None,
    status: Optional[str] = None,
) -> List[Order]:
    query = db.query(Order)
    if quote_id is not None:
        query = query.filter(Order.quote_id == quote_id)
    if status:
        query = query.filter(Order.status == status)
    return query.offset(skip).limit(limit).all()


def create_order(db: Session, order: OrderCreate) -> Order:
    # Validate that the referenced quote exists.
    if not (
        db.query(Quote).filter(Quote.quote_id == order.quote_id).first()
    ):
        raise ValueError(f"Quote with quote_id={order.quote_id} does not exist.")

    db_order = Order(**order.model_dump())
    db.add(db_order)
    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError(
            "Failed to create order: foreign key or constraint violation."
        )
    db.refresh(db_order)
    return db_order


def update_order(
    db: Session, order_id: int, order: OrderUpdate
) -> Optional[Order]:
    db_order = get_order(db, order_id)
    if not db_order:
        return None

    update_data = order.model_dump(exclude_unset=True)

    if "quote_id" in update_data:
        if not (
            db.query(Quote).filter(Quote.quote_id == update_data["quote_id"]).first()
        ):
            raise ValueError(
                f"Quote with quote_id={update_data['quote_id']} does not exist."
            )

    for field, value in update_data.items():
        setattr(db_order, field, value)

    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError(
            "Failed to update order: foreign key or constraint violation."
        )
    db.refresh(db_order)
    return db_order


def delete_order(db: Session, order_id: int) -> bool:
    db_order = get_order(db, order_id)
    if not db_order:
        return False
    db.delete(db_order)
    db.commit()
    return True
