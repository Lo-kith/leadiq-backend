"""
Pydantic schemas for the Order resource.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class OrderBase(BaseModel):
    quote_id: int = Field(..., gt=0)
    status: str = Field("pending", min_length=1, max_length=50)


class OrderCreate(OrderBase):
    pass


class OrderUpdate(BaseModel):
    quote_id: Optional[int] = Field(None, gt=0)
    status: Optional[str] = Field(None, min_length=1, max_length=50)


class OrderResponse(OrderBase):
    order_id: int
    order_date: datetime

    model_config = {"from_attributes": True}
