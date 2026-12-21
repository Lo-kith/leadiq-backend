"""
Pydantic schemas for the Revenue Reconciliation Engine.
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


# --- Individual discrepancy records ---


class ClosedWonRevenue(BaseModel):
    total_opportunity_revenue: float
    opportunity_count: int


class ActivatedOrderRevenue(BaseModel):
    total_order_revenue: float
    order_count: int


class ClosedWonWithoutOrder(BaseModel):
    opp_id: int
    account: int
    lead_id: int
    stage: str
    amount: float
    owner: str


class RejectedOrDraftQuote(BaseModel):
    quote_id: int
    opp_id: int
    list_price: float
    discount_pct: float
    net_price: float
    status: str


class DuplicateOrderReference(BaseModel):
    quote_id: int
    order_count: int


class RevenueDiscrepancy(BaseModel):
    opp_id: int
    opportunity_amount: float
    activated_order_revenue: float
    discrepancy_amount: float


# --- Aggregate reconciliation result ---


class ReconciliationResult(BaseModel):
    run_id: str
    closed_won_revenue: ClosedWonRevenue
    activated_order_revenue: ActivatedOrderRevenue
    closed_won_without_orders: List[ClosedWonWithoutOrder]
    rejected_or_draft_quotes: List[RejectedOrDraftQuote]
    duplicate_order_references: List[DuplicateOrderReference]
    revenue_discrepancies: List[RevenueDiscrepancy]
    total_discrepancies: int


class ReconciliationAuditLogResponse(BaseModel):
    id: int
    run_id: str
    check_type: str
    entity_type: str
    entity_id: int
    description: str
    expected_amount: Optional[float] = None
    actual_amount: Optional[float] = None
    discrepancy_amount: Optional[float] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReconciliationRunRequest(BaseModel):
    run_id: Optional[str] = Field(
        None, description="Custom run identifier. Auto-generated if omitted."
    )


class ReconciliationRunResponse(BaseModel):
    run_id: str
    summary: ReconciliationResult
    audit_entries_created: int
