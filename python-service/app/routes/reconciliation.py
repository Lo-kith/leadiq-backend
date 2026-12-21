"""
FastAPI routes for the Revenue Reconciliation Engine.

Endpoints:
- POST   /reconciliation/run           - execute a reconciliation run
- GET    /reconciliation/audit-log     - list reconciliation audit entries
- GET    /reconciliation/audit-log/{id} - get a single audit entry
"""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.services.reconciliation_service import (
    ReconciliationService,
    get_reconciliation_service,
)
from app.models.reconciliation import ReconciliationAuditLog
from app.schemas.reconciliation import (
    ReconciliationRunRequest,
    ReconciliationRunResponse,
    ReconciliationAuditLogResponse,
)

router = APIRouter(prefix="/reconciliation", tags=["reconciliation"])


@router.post("/run", response_model=ReconciliationRunResponse)
def run_reconciliation(
    request: ReconciliationRunRequest,
    service: ReconciliationService = Depends(get_reconciliation_service),
):
    """
    Execute a full revenue reconciliation run.

    Calculates Closed Won opportunity revenue, activated order revenue,
    identifies gaps (opportunities without orders, rejected/draft quotes,
    duplicate order references, revenue discrepancies), and writes every
    finding to the audit log.

    All calculations are performed via raw SQL JOINs and aggregation — no
    Python-side filtering of row data.
    """
    try:
        result = service.run_reconciliation(run_id=request.run_id)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Reconciliation failed: {exc}",
        )
    return result


@router.get("/audit-log", response_model=List[ReconciliationAuditLogResponse])
def list_audit_log(
    skip: int = 0,
    limit: int = 100,
    run_id: Optional[str] = None,
    check_type: Optional[str] = None,
    service: ReconciliationService = Depends(get_reconciliation_service),
):
    """List reconciliation audit log entries with optional filtering."""
    return service.get_audit_log(
        skip=skip, limit=limit, run_id=run_id, check_type=check_type
    )


@router.get(
    "/audit-log/{audit_id}", response_model=ReconciliationAuditLogResponse
)
def get_audit_entry(
    audit_id: int,
    service: ReconciliationService = Depends(get_reconciliation_service),
):
    """Retrieve a single reconciliation audit log entry by ID."""
    entry = (
        service.db.query(ReconciliationAuditLog)
        .filter(ReconciliationAuditLog.id == audit_id)
        .first()
    )
    if not entry:
        raise HTTPException(
            status_code=404, detail="Audit log entry not found"
        )
    return entry
