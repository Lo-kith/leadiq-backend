"""
Pydantic schemas for the Quote resource.
"""

from typing import Optional
from pydantic import BaseModel, Field


class QuoteBase(BaseModel):
    opp_id: int = Field(..., gt=0)
    list_price: int = Field(..., ge=0)
    discount_pct: int = Field(0, ge=0, le=100)
    net_price: int = Field(..., ge=0)
    status: str = Field("draft", min_length=1, max_length=50)


class QuoteCreate(QuoteBase):
    pass


class QuoteUpdate(BaseModel):
    opp_id: Optional[int] = Field(None, gt=0)
    list_price: Optional[int] = Field(None, ge=0)
    discount_pct: Optional[int] = Field(None, ge=0, le=100)
    net_price: Optional[int] = Field(None, ge=0)
    status: Optional[str] = Field(None, min_length=1, max_length=50)


class QuoteResponse(QuoteBase):
    quote_id: int

    model_config = {"from_attributes": True}
