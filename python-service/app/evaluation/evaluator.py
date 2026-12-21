"""
Quality evaluation for the email classification service.

Runs the classifier over a manually labelled dataset, computes accuracy,
builds a confusion matrix, and tracks incorrect classifications.
"""

from __future__ import annotations

from typing import Dict, List

from app.services.classification_service import ClassificationService
from app.schemas.classification import ClassificationRequest
from app.evaluation.dataset import LabelledEmail, get_dataset


def _empty_confusion_matrix(categories: List[str]) -> Dict[str, Dict[str, int]]:
    return {actual: {pred: 0 for pred in categories} for actual in categories}


def run_evaluation(
    service: ClassificationService,
    dataset: List[LabelledEmail] | None = None,
) -> dict:
    """
    Evaluate the classifier against labelled data.

    For each labelled email, calls the classifier via the service, records the
    predicted category, and compares it to the expected category.

    Returns a dict with:
      - total: number of emails evaluated
      - correct: number of correct predictions
      - accuracy: correct / total
      - confusion_matrix: {actual: {predicted: count}}
      - incorrect: list of {id, email, expected, predicted, reason}
    """
    categories = [
        "sales_enquiry",
        "support_issue",
        "billing_question",
        "other",
    ]
    dataset = dataset or get_dataset()

    confusion = _empty_confusion_matrix(categories)
    incorrect: List[dict] = []
    correct = 0

    for entry in dataset:
        email = entry["email"]
        expected = entry["category"]

        # Classify via the service (hits Ollama and persists).
        request = ClassificationRequest(email_text=email)
        result = service.classify_email(request)
        predicted = result.category

        confusion[expected][predicted] += 1

        if predicted == expected:
            correct += 1
        else:
            incorrect.append(
                {
                    "id": result.id,
                    "email": email[:200],
                    "expected": expected,
                    "predicted": predicted,
                    "reason": result.reason,
                }
            )

    total = len(dataset)
    accuracy = correct / total if total else 0.0

    return {
        "total": total,
        "correct": correct,
        "accuracy": round(accuracy, 4),
        "confusion_matrix": confusion,
        "incorrect": incorrect,
    }
