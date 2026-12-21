"""
CustomerAccount model.

Represents a customer account that can own one or more opportunities.
"""

from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class CustomerAccount(Base):
    __tablename__ = "customer_accounts"

    account_id = Column(Integer, primary_key=True, index=True)
    company = Column(String(255), nullable=False, unique=True, index=True)
    owner = Column(String(255), nullable=False)

    # One-to-many: one account can have many opportunities.
    opportunities = relationship("Opportunity", back_populates="account_rel")

    __table_args__ = ()

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CustomerAccount(account_id={self.account_id}, company={self.company!r})>"
