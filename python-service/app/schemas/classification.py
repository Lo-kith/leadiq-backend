"""
Pydantic schemas for the email classification resource.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ClassificationRequest(BaseModel):
    email_text: str = Field(
        ...,
        min_length=1,
        max_length=20_000,
        description="Raw customer email text to classify.",
    )


class ModelClassification(BaseModel):
    """The raw shape we require the Ollama model to return."""

    category: str = Field(..., description="One of the allowed classification categories.")
    reason: str = Field(..., description="One-line explanation for the classification.")


class ClassificationResponse(BaseModel):
    id: int
    email_text: str
    category: str
    reason: str
    model: str
    corrected_category: Optional[str] = None
    corrected_by: Optional[str] = None
    corrected_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ClassificationCreate(BaseModel):
    category: str
    reason: str
    model: str


class CorrectionRequest(BaseModel):
    corrected_category: str = Field(
        ..., min_length=1, max_length=50, description="Manual override category."
    )
    corrected_by: Optional[str] = Field(
        None, max_length=255, description="Identifier of the person making the correction."
    )


class CorrectionResponse(BaseModel):
    id: int
    category: str
    corrected_category: Optional[str]
    final_category: str
    is_corrected: bool

    model_config = {"from_attributes": True}
