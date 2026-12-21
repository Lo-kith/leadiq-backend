"""
Ollama HTTP client for email classification.

Provides a small, testable wrapper around Ollama's /api/chat endpoint with:
- configurable base URL and model
- request timeouts
- structured prompt construction
- JSON parsing and validation of the model response
- clear, distinct error types for unavailable service vs malformed response
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List

import httpx

from app.utils.prompt import ALLOWED_CATEGORIES, build_messages

logger = logging.getLogger(__name__)


class OllamaError(Exception):
    """Base class for Ollama client errors."""


class OllamaUnavailableError(OllamaError):
    """Raised when the Ollama service cannot be reached."""


class OllamaTimeoutError(OllamaError):
    """Raised when the Ollama request times out."""


class InvalidClassificationError(OllamaError):
    """Raised when the model response is malformed or contains an invalid category."""


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def _endpoint(self, path: str) -> str:
        return f"{self.base_url}{path}"

    def classify(self, email_text: str) -> Dict[str, Any]:
        """
        Send an email to the configured Ollama model and return a validated
        classification dict: {"category": ..., "reason": ...}.

        Raises:
            OllamaUnavailableError: if Ollama cannot be reached.
            OllamaTimeoutError: if the request exceeds the configured timeout.
            InvalidClassificationError: if the response is not valid JSON or
                the category is not one of the allowed values.
        """
        messages = build_messages(email_text)
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.0},
        }

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.post(
                    self._endpoint("/api/chat"),
                    json=payload,
                )
        except httpx.ConnectError as exc:
            logger.error("Ollama connection failed: %s", exc)
            raise OllamaUnavailableError(
                f"Cannot reach Ollama at {self.base_url}"
            ) from exc
        except httpx.TimeoutException as exc:
            logger.error("Ollama request timed out after %ss: %s", self.timeout, exc)
            raise OllamaTimeoutError(
                f"Ollama request timed out after {self.timeout}s"
            ) from exc
        except httpx.RequestError as exc:
            logger.error("Ollama request error: %s", exc)
            raise OllamaUnavailableError(str(exc)) from exc

        if response.status_code >= 400:
            logger.error(
                "Ollama returned HTTP %s: %s",
                response.status_code,
                response.text[:200],
            )
            raise OllamaUnavailableError(
                f"Ollama returned HTTP {response.status_code}"
            )

        try:
            data = response.json()
        except (ValueError, json.JSONDecodeError) as exc:
            logger.error("Ollama returned non-JSON: %s", response.text[:200])
            raise InvalidClassificationError(
                "Ollama returned a non-JSON response"
            ) from exc

        message = data.get("message") if isinstance(data, dict) else None
        content = message.get("content") if isinstance(message, dict) else None
        if not content or not isinstance(content, str):
            logger.error("Ollama response missing message content: %s", data)
            raise InvalidClassificationError(
                "Ollama response missing message content"
            )

        # Strip any accidental markdown fencing.
        content = content.strip()
        if content.startswith("```"):
            content = content.split("```", 2)[-1].strip()
            if content.startswith("json"):
                content = content[4:].strip()

        try:
            parsed = json.loads(content)
        except (ValueError, json.JSONDecodeError) as exc:
            logger.error("Model content is not valid JSON: %s", content[:200])
            raise InvalidClassificationError(
                "Model response is not valid JSON"
            ) from exc

        if not isinstance(parsed, dict):
            raise InvalidClassificationError("Model response is not a JSON object")

        category = parsed.get("category")
        reason = parsed.get("reason")

        if not isinstance(category, str) or category not in ALLOWED_CATEGORIES:
            raise InvalidClassificationError(
                f"Invalid or missing category: {category!r}. "
                f"Allowed: {', '.join(ALLOWED_CATEGORIES)}"
            )

        if not isinstance(reason, str) or not reason.strip():
            raise InvalidClassificationError("Missing or empty 'reason' field")

        return {"category": category, "reason": reason.strip()}
