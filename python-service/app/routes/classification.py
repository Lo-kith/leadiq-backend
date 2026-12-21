"""
FastAPI routes for email classification.

Endpoints:
- POST   /classify          - classify a customer email via Ollama
- GET    /classifications   - list stored classifications (with filters)
- GET    /classifications/{id} - get one classification
- PATCH  /classifications/{id}/correct - manually correct a classification
- DELETE /classifications/{id} - delete a classification
- POST   /evaluate          - run quality evaluation on a labelled dataset
"""

from __future__ import annotations

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status

from app.services.classification_service import (
    ClassificationService,
    get_classification_service,
    OllamaUnavailableError,
    OllamaTimeoutError,
    InvalidClassificationError,
)
from app.schemas.classification import (
    ClassificationRequest,
    ClassificationResponse,
    CorrectionRequest,
    CorrectionResponse,
)
from app.evaluation.evaluator import run_evaluation
from app.evaluation.dataset import LABELLED_DATASET

router = APIRouter(prefix="/classifications", tags=["classification"])


@router.post(
    "/classify",
    response_model=ClassificationResponse,
    status_code=status.HTTP_201_CREATED,
)
def classify_email(
    request: ClassificationRequest,
    service: ClassificationService = Depends(get_classification_service),
):
    """
    Classify a customer email.

    The email text is sent to the configured Ollama model with a structured
    prompt. The model must return JSON with `category` and `reason`. The
    category is validated against allowed values before being stored.
    """
    try:
        return service.classify_email(request)
    except OllamaUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )
    except OllamaTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=str(exc),
        )
    except InvalidClassificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )


@router.get("/", response_model=List[ClassificationResponse])
def list_classifications(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    corrected: Optional[bool] = None,
    service: ClassificationService = Depends(get_classification_service),
):
    """List stored classifications with optional filtering."""
    return service.list_classifications(
        skip=skip, limit=limit, category=category, corrected=corrected
    )


@router.get("/{classification_id}", response_model=ClassificationResponse)
def get_classification(
    classification_id: int,
    service: ClassificationService = Depends(get_classification_service),
):
    """Retrieve a single classification by ID."""
    result = service.get_classification(classification_id)
    if not result:
        raise HTTPException(status_code=404, detail="Classification not found")
    return result


@router.patch(
    "/{classification_id}/correct",
    response_model=CorrectionResponse,
)
def correct_classification(
    classification_id: int,
    correction: CorrectionRequest,
    service: ClassificationService = Depends(get_classification_service),
):
    """
    Manually correct a classification.

    The corrected category is validated against allowed values. The original
    model category is preserved for audit.
    """
    try:
        result = service.correct_classification(classification_id, correction)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not result:
        raise HTTPException(status_code=404, detail="Classification not found")
    return result


@router.delete("/{classification_id}")
def delete_classification(
    classification_id: int,
    service: ClassificationService = Depends(get_classification_service),
):
    """Delete a classification record by ID."""
    if not service.delete_classification(classification_id):
        raise HTTPException(status_code=404, detail="Classification not found")
    return {"detail": "Classification deleted"}


@router.post("/evaluate")
def evaluate_classifier(
    service: ClassificationService = Depends(get_classification_service),
):
    """
    Run quality evaluation against the manually labelled dataset.

    Returns accuracy, a confusion matrix, and a list of incorrect
    classifications.
    """
    results = run_evaluation(service, LABELLED_DATASET)
    return results
