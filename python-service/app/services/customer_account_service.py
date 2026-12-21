"""
Business logic for the CustomerAccount resource.
"""

from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import exc as sa_exc

from app.models.customer_account import CustomerAccount
from app.schemas.customer_account import CustomerAccountCreate, CustomerAccountUpdate


def get_account(db: Session, account_id: int) -> Optional[CustomerAccount]:
    return (
        db.query(CustomerAccount)
        .filter(CustomerAccount.account_id == account_id)
        .first()
    )


def get_account_by_company(db: Session, company: str) -> Optional[CustomerAccount]:
    return (
        db.query(CustomerAccount)
        .filter(CustomerAccount.company == company)
        .first()
    )


def get_accounts(db: Session, skip: int = 0, limit: int = 100) -> List[CustomerAccount]:
    return db.query(CustomerAccount).offset(skip).limit(limit).all()


def create_account(
    db: Session, account: CustomerAccountCreate
) -> CustomerAccount:
    if get_account_by_company(db, account.company):
        raise ValueError(
            f"A customer account with company '{account.company}' already exists."
        )
    db_account = CustomerAccount(**account.model_dump())
    db.add(db_account)
    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError(
            f"A customer account with company '{account.company}' already exists."
        )
    db.refresh(db_account)
    return db_account


def update_account(
    db: Session, account_id: int, account: CustomerAccountUpdate
) -> Optional[CustomerAccount]:
    db_account = get_account(db, account_id)
    if not db_account:
        return None

    update_data = account.model_dump(exclude_unset=True)
    if "company" in update_data and update_data["company"] != db_account.company:
        existing = get_account_by_company(db, update_data["company"])
        if existing and existing.account_id != account_id:
            raise ValueError(
                f"A customer account with company '{update_data['company']}' "
                "already exists."
            )

    for field, value in update_data.items():
        setattr(db_account, field, value)

    try:
        db.commit()
    except sa_exc.IntegrityError:
        db.rollback()
        raise ValueError("Update failed due to a constraint violation.")
    db.refresh(db_account)
    return db_account


def delete_account(db: Session, account_id: int) -> bool:
    db_account = get_account(db, account_id)
    if not db_account:
        return False
    db.delete(db_account)
    db.commit()
    return True
