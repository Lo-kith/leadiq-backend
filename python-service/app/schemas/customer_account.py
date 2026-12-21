"""
Pydantic schemas for the CustomerAccount resource.
"""

from typing import Optional
from pydantic import BaseModel, Field


class CustomerAccountBase(BaseModel):
    company: str = Field(..., min_length=1, max_length=255)
    owner: str = Field(..., min_length=1, max_length=255)


class CustomerAccountCreate(CustomerAccountBase):
    pass


class CustomerAccountUpdate(BaseModel):
    company: Optional[str] = Field(None, min_length=1, max_length=255)
    owner: Optional[str] = Field(None, min_length=1, max_length=255)


class CustomerAccountResponse(CustomerAccountBase):
    account_id: int

    model_config = {"from_attributes": True}
