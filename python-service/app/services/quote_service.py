"""
Business logic for the Quote resource.

net_price is derived from list_price and discount_pct:
    net_price = list_price * (1 - discount_pct / 100)
The value is enforced both in the service layer and by a CHECK constraint
in the database.
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import exc as sa_exc

from app.models.quote import Quote
from app.models.opportunity import Opportunity
from app.schemas.quote import QuoteCreate, QuoteUpdate


def _compute_net_price(list_price: int, discount_pct: int) -> int:
    return int(list_price * (1 - discount_pct / 100))


def get_quote(db: Session, quote_id: int) -> Optional[Quote]:
    return db.query(Quote).filter(Quote.quote_id == quote_id).first()


def get_quotes(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    opp_id: Optional[int] = None,
    status: Optional[str] = None,
) -> List[Quote]:
    query = db.query(Quote)
    if opp_id is not None:
        query = query.filter(Quote.opp_id == opp_id)
    if status:
        query = query.filter(Quote.status == status)
    return query.offset(skip).limit(limit).all()


def create_quote(db: Session, quote: QuoteCreate) -> Quote:
    # Validate that the referenced opportunity exists.
    if not (
        db.query(Opportunity).filter(Opportunity.opp_id == quote.opp_id).first()
    ):
        raise ValueError(f"Opportunity with opp_id={quote.opp_id} does not exist.")

    net_price = _compute_net_price(quote.list_price, quote.discount_pct)

    db_quote = Quote(
        opp_id=quote.opp_id,
        list_price=quote.list_price,
        discount_pct=quote.discount_pct,
        net_price=net_price,
        status=quote.status,
    )
    db.add(db_quote)
    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError(
            "Failed to create quote: foreign key or constraint violation."
        )
    db.refresh(db_quote)
    return db_quote


def update_quote(
    db: Session, quote_id: int, quote: QuoteUpdate
) -> Optional[Quote]:
    db_quote = get_quote(db, quote_id)
    if not db_quote:
        return None

    update_data = quote.model_dump(exclude_unset=True)

    list_price = update_data.get("list_price", db_quote.list_price)
    discount_pct = update_data.get("discount_pct", db_quote.discount_pct)

    # Recompute net_price whenever list_price or discount_pct changes.
    if "list_price" in update_data or "discount_pct" in update_data:
        update_data["net_price"] = _compute_net_price(list_price, discount_pct)

    if "opp_id" in update_data:
        if not (
            db.query(Opportunity)
            .filter(Opportunity.opp_id == update_data["opp_id"])
            .first()
        ):
            raise ValueError(
                f"Opportunity with opp_id={update_data['opp_id']} does not exist."
            )

    for field, value in update_data.items():
        setattr(db_quote, field, value)

    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError(
            "Failed to update quote: foreign key or constraint violation."
        )
    db.refresh(db_quote)
    return db_quote


def delete_quote(db: Session, quote_id: int) -> bool:
    """Delete a quote and its dependent orders (cascade)."""
    db_quote = get_quote(db, quote_id)
    if not db_quote:
        return False
    db.delete(db_quote)
    db.commit()
    return True
