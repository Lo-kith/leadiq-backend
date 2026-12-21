"""
Opportunity model.

Represents a sales opportunity linked to a lead and a customer account.
One opportunity can have many quotes.
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    Index,
    CheckConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Opportunity(Base):
    __tablename__ = "opportunities"

    opp_id = Column(Integer, primary_key=True, index=True)
    account = Column(
        Integer,
        ForeignKey("customer_accounts.account_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    lead_id = Column(
        Integer,
        ForeignKey("leads.lead_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    stage = Column(String(50), nullable=False, index=True)
    amount = Column(Integer, nullable=False)  # stored in minor currency units
    close_date = Column(DateTime, nullable=True, index=True)
    owner = Column(String(255), nullable=False, index=True)

    # Relationships
    lead = relationship("Lead", back_populates="opportunities")
    account_rel = relationship("CustomerAccount", back_populates="opportunities")
    quotes = relationship(
        "Quote", back_populates="opportunity", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "amount >= 0", name="chk_opportunities_amount_non_negative"
        ),
        Index("ix_opportunities_lead_stage", "lead_id", "stage"),
        Index("ix_opportunities_account_stage", "account", "stage"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Opportunity(opp_id={self.opp_id}, stage={self.stage!r})>"
