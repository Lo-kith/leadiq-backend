"""
Pydantic schemas for the Opportunity resource.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class OpportunityBase(BaseModel):
    account: int = Field(..., gt=0)
    lead_id: int = Field(..., gt=0)
    stage: str = Field(..., min_length=1, max_length=50)
    amount: int = Field(..., ge=0)
    close_date: Optional[datetime] = None
    owner: str = Field(..., min_length=1, max_length=255)


class OpportunityCreate(OpportunityBase):
    pass


class OpportunityUpdate(BaseModel):
    account: Optional[int] = Field(None, gt=0)
    lead_id: Optional[int] = Field(None, gt=0)
    stage: Optional[str] = Field(None, min_length=1, max_length=50)
    amount: Optional[int] = Field(None, ge=0)
    close_date: Optional[datetime] = None
    owner: Optional[str] = Field(None, min_length=1, max_length=255)


class OpportunityResponse(OpportunityBase):
    opp_id: int

    model_config = {"from_attributes": True}
