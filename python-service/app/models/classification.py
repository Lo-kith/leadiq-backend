"""
ClassificationResult model.

Stores the result of classifying a customer email, including the original
classification and any manual correction. Kept entirely separate from the
existing MongoDB-backed Lead domain.
"""

from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    CheckConstraint,
    Index,
)
from app.database import Base


class ClassificationResult(Base):
    __tablename__ = "classification_results"

    id = Column(Integer, primary_key=True, index=True)
    email_text = Column(Text, nullable=False)
    category = Column(String(50), nullable=False, index=True)
    reason = Column(String(1000), nullable=False)
    model = Column(String(100), nullable=False)
    corrected_category = Column(String(50), nullable=True, index=True)
    corrected_by = Column(String(255), nullable=True)
    corrected_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    __table_args__ = (
        CheckConstraint(
            "category IN ('sales_enquiry', 'support_issue', 'billing_question', 'other')",
            name="chk_classification_category_valid",
        ),
        CheckConstraint(
            "corrected_category IS NULL OR corrected_category IN "
            "('sales_enquiry', 'support_issue', 'billing_question', 'other')",
            name="chk_classification_corrected_category_valid",
        ),
        Index("ix_classification_results_category_created", "category", "created_at"),
    )

    @property
    def final_category(self) -> str:
        """Return the corrected category if a manual override exists, else the model category."""
        return self.corrected_category or self.category

    @property
    def is_corrected(self) -> bool:
        return self.corrected_category is not None

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<ClassificationResult(id={self.id}, category={self.category!r}, "
            f"final={self.final_category!r})>"
        )
