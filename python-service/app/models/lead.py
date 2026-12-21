"""
Lead model.

Represents a sales lead in the relational layer. This table is independent
of the existing MongoDB `leads` collection in the Node backend; it exists
alongside it for the new sales-operations domain.
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Index, CheckConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class Lead(Base):
    __tablename__ = "leads"

    lead_id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), nullable=False, index=True)
    company = Column(String(255), nullable=False, index=True)
    country = Column(String(100), nullable=True, index=True)
    employees = Column(Integer, nullable=True)
    source = Column(String(100), nullable=True)
    status = Column(String(50), nullable=False, default="new", index=True)
    created_date = Column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )

    # One-to-many: one lead can have many opportunities.
    opportunities = relationship(
        "Opportunity", back_populates="lead", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "employees IS NULL OR employees >= 0",
            name="chk_leads_employees_non_negative",
        ),
        Index("ix_leads_company_status", "company", "status"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Lead(lead_id={self.lead_id}, name={self.name!r})>"
