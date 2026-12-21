"""
Pydantic schemas for the Lead resource.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class LeadBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    company: str = Field(..., min_length=1, max_length=255)
    country: Optional[str] = Field(None, max_length=100)
    employees: Optional[int] = Field(None, ge=0)
    source: Optional[str] = Field(None, max_length=100)
    status: str = Field("new", min_length=1, max_length=50)


class LeadCreate(LeadBase):
    pass


class LeadUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None
    company: Optional[str] = Field(None, min_length=1, max_length=255)
    country: Optional[str] = Field(None, max_length=100)
    employees: Optional[int] = Field(None, ge=0)
    source: Optional[str] = Field(None, max_length=100)
    status: Optional[str] = Field(None, min_length=1, max_length=50)


class LeadResponse(LeadBase):
    lead_id: int
    created_date: datetime

    model_config = {"from_attributes": True}
