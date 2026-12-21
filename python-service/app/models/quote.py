"""
Quote model.

Represents a formal quote derived from an opportunity. One quote can have
many orders. net_price is derived from list_price and discount_pct and is
enforced at both the ORM/service and database constraint level.
"""

from sqlalchemy import (
    Column,
    Integer,
    String,
    ForeignKey,
    CheckConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Quote(Base):
    __tablename__ = "quotes"

    quote_id = Column(Integer, primary_key=True, index=True)
    opp_id = Column(
        Integer,
        ForeignKey("opportunities.opp_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    list_price = Column(Integer, nullable=False)  # minor currency units
    discount_pct = Column(Integer, nullable=False, default=0)
    net_price = Column(Integer, nullable=False)  # minor currency units
    status = Column(String(50), nullable=False, default="draft", index=True)

    # Relationships
    opportunity = relationship("Opportunity", back_populates="quotes")
    orders = relationship(
        "Order", back_populates="quote", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "list_price >= 0", name="chk_quotes_list_price_non_negative"
        ),
        CheckConstraint(
            "discount_pct >= 0 AND discount_pct <= 100",
            name="chk_quotes_discount_pct_range",
        ),
        CheckConstraint(
            "net_price >= 0", name="chk_quotes_net_price_non_negative"
        ),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Quote(quote_id={self.quote_id}, net_price={self.net_price})>"
