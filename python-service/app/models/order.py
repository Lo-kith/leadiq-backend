"""
Order model.

Represents a customer order placed against an accepted quote.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship

from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    order_id = Column(Integer, primary_key=True, index=True)
    quote_id = Column(
        Integer,
        ForeignKey("quotes.quote_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    order_date = Column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )
    status = Column(String(50), nullable=False, default="pending", index=True)

    # Relationships
    quote = relationship("Quote", back_populates="orders")

    __table_args__ = (
        Index("ix_orders_quote_status", "quote_id", "status"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Order(order_id={self.order_id}, status={self.status!r})>"
