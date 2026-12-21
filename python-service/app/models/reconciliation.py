"""
ReconciliationAuditLog model.

Stores the results of each revenue reconciliation run. Every discrepancy
detected by the engine is recorded here as an audit trail entry.
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Numeric,
    Index,
    CheckConstraint,
)
from app.database import Base


class ReconciliationAuditLog(Base):
    __tablename__ = "reconciliation_audit_log"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(64), nullable=False, index=True)
    check_type = Column(
        String(50), nullable=False, index=True
    )  # e.g. closed_won_without_order, revenue_discrepancy
    entity_type = Column(
        String(30), nullable=False
    )  # opportunity, order, quote
    entity_id = Column(Integer, nullable=False, index=True)
    description = Column(Text, nullable=False)
    expected_amount = Column(Numeric(12, 2), nullable=True)
    actual_amount = Column(Numeric(12, 2), nullable=True)
    discrepancy_amount = Column(Numeric(12, 2), nullable=True)
    created_at = Column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )

    __table_args__ = (
        CheckConstraint(
            "check_type IN "
            "('closed_won_revenue', 'activated_order_revenue', "
            "'closed_won_without_order', 'rejected_or_draft_quotes', "
            "'duplicate_order_references', 'revenue_discrepancy')",
            name="chk_reconciliation_check_type_valid",
        ),
        Index(
            "ix_reconciliation_audit_run_check", "run_id", "check_type"
        ),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<ReconciliationAuditLog(id={self.id}, "
            f"check_type={self.check_type!r}, entity_id={self.entity_id})>"
        )
