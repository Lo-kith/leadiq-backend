"""
Business logic for email classification.

Coordinates the Ollama client, persists results to SQLite, and handles manual
corrections. All mutating operations run inside an explicit SQLAlchemy
transaction.
"""

from __future__ import annotations

from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import exc as sa_exc

from app.database import SessionLocal
from app.models.classification import ClassificationResult
from app.schemas.classification import (
    ClassificationRequest,
    ClassificationCreate,
    ClassificationResponse,
    CorrectionRequest,
    CorrectionResponse,
    ModelClassification,
)
from app.services.ollama_client import (
    OllamaClient,
    OllamaError,
    OllamaUnavailableError,
    OllamaTimeoutError,
    InvalidClassificationError,
)

ALLOWED_CATEGORIES = (
    "sales_enquiry",
    "support_issue",
    "billing_question",
    "other",
)


class ClassificationService:
    def __init__(self, ollama_client: OllamaClient, db: Session) -> None:
        self.ollama = ollama_client
        self.db = db

    def classify_email(
        self, request: ClassificationRequest
    ) -> ClassificationResponse:
        """
        Classify a customer email via Ollama, persist the result, and return it.

        The model response is validated before being stored. If Ollama is
        unavailable or returns malformed data, an appropriate exception is
        raised and nothing is written to the database.
        """
        try:
            result = self.ollama.classify(request.email_text)
        except OllamaUnavailableError:
            raise
        except OllamaTimeoutError:
            raise
        except OllamaError as exc:
            raise InvalidClassificationError(str(exc)) from exc

        category = result["category"]
        reason = result["reason"]

        db_result = ClassificationResult(
            email_text=request.email_text,
            category=category,
            reason=reason,
            model=self.ollama.model,
        )
        self.db.add(db_result)
        try:
            self.db.commit()
        except sa_exc.IntegrityError:
            self.db.rollback()
            raise InvalidClassificationError(
                "Database constraint violation while saving classification"
            )
        self.db.refresh(db_result)

        return ClassificationResponse.model_validate(db_result)

    def get_classification(self, classification_id: int) -> Optional[ClassificationResult]:
        return (
            self.db.query(ClassificationResult)
            .filter(ClassificationResult.id == classification_id)
            .first()
        )

    def list_classifications(
        self,
        skip: int = 0,
        limit: int = 100,
        category: Optional[str] = None,
        corrected: Optional[bool] = None,
    ) -> List[ClassificationResult]:
        query = self.db.query(ClassificationResult)
        if category:
            query = query.filter(ClassificationResult.category == category)
        if corrected is True:
            query = query.filter(ClassificationResult.corrected_category.is_not(None))
        elif corrected is False:
            query = query.filter(ClassificationResult.corrected_category.is_(None))
        return query.offset(skip).limit(limit).all()

    def correct_classification(
        self,
        classification_id: int,
        correction: CorrectionRequest,
    ) -> Optional[CorrectionResponse]:
        """
        Apply a manual correction to a classification.

        The corrected_category is validated against allowed values. The
        original model category is preserved for audit purposes.
        """
        if correction.corrected_category not in ALLOWED_CATEGORIES:
            raise ValueError(
                f"Invalid category: {correction.corrected_category!r}. "
                f"Allowed: {', '.join(ALLOWED_CATEGORIES)}"
            )

        db_result = self.get_classification(classification_id)
        if not db_result:
            return None

        db_result.corrected_category = correction.corrected_category
        db_result.corrected_by = correction.corrected_by
        from datetime import datetime

        db_result.corrected_at = datetime.utcnow()

        try:
            self.db.commit()
        except sa_exc.IntegrityError:
            self.db.rollback()
            raise ValueError("Database constraint violation while correcting classification")
        self.db.refresh(db_result)

        return CorrectionResponse(
            id=db_result.id,
            category=db_result.category,
            corrected_category=db_result.corrected_category,
            final_category=db_result.final_category,
            is_corrected=db_result.is_corrected,
        )

    def delete_classification(self, classification_id: int) -> bool:
        db_result = self.get_classification(classification_id)
        if not db_result:
            return False
        self.db.delete(db_result)
        self.db.commit()
        return True


def get_classification_service() -> ClassificationService:
    """
    FastAPI dependency factory. Reads Ollama configuration from environment
    variables and opens a short-lived database session per request.
    """
    import os
    from app.database import engine

    base_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    model = os.getenv("OLLAMA_MODEL", "qwen3:4b")
    timeout = float(os.getenv("CLASSIFICATION_TIMEOUT_SECONDS", "30"))

    ollama_client = OllamaClient(base_url=base_url, model=model, timeout=timeout)
    db = SessionLocal()
    try:
        yield ClassificationService(ollama_client=ollama_client, db=db)
    finally:
        db.close()
