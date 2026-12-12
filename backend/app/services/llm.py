"""LLM provider abstraction supporting mock, Gemini, and OpenRouter."""

from __future__ import annotations

import json
import logging
from typing import Optional, Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMError(Exception):
    """Raised when an LLM provider fails or returns invalid structured output."""


class LLMClient:
    """Unified interface for structured LLM calls with bounded retries."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self.provider = (self.settings.llm_provider or "mock").strip().lower()
        self.model = (self.settings.llm_model or "").strip()
        self.timeout = self.settings.llm_timeout_seconds
        self.max_retries = self.settings.llm_max_retries

    @property
    def is_mock(self) -> bool:
        return self.provider == "mock" or (
            self.provider == "gemini" and not self.settings.gemini_api_key
        ) or (
            self.provider == "openrouter" and not self.settings.openrouter_api_key
        )

    def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        mock_factory: callable,
    ) -> tuple[T, str]:
        """Return (validated_model, source_label). Never fabricates on live failure."""
        if self.is_mock:
            return mock_factory(), "mock"

        last_err: Optional[Exception] = None
        for attempt in range(self.max_retries + 1):
            try:
                raw_text = self._call_provider(prompt)
                cleaned = self._extract_json(raw_text)
                parsed = schema.model_validate_json(cleaned)
                return parsed, f"{self.provider}:{self.model or 'configured'}"
            except (httpx.HTTPError, TimeoutError, ValidationError, json.JSONDecodeError, LLMError) as exc:
                last_err = exc
                logger.warning(
                    "LLM attempt %d/%d failed (%s): %s",
                    attempt + 1,
                    self.max_retries + 1,
                    self.provider,
                    exc,
                )
        raise LLMError(f"LLM provider '{self.provider}' failed after retries: {last_err}")

    def _call_provider(self, prompt: str) -> str:
        if self.provider == "gemini":
            if not self.model:
                raise LLMError("LLM_MODEL must be configured for Gemini provider.")
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{self.model}:generateContent"
            )
            headers = {"x-goog-api-key": self.settings.gemini_api_key}
            body = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            }
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, headers=headers, json=body)
                resp.raise_for_status()
                data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                raise LLMError("Empty candidates from Gemini API.")
            parts = candidates[0].get("content", {}).get("parts", [])
            if not parts or "text" not in parts[0]:
                raise LLMError("Missing text in Gemini response.")
            return parts[0]["text"]

        if self.provider == "openrouter":
            if not self.model:
                raise LLMError("LLM_MODEL must be configured for OpenRouter provider.")
            url = "https://openrouter.ai/api/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.settings.openrouter_api_key}",
                "Content-Type": "application/json",
            }
            body = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"},
            }
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, headers=headers, json=body)
                resp.raise_for_status()
                data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                raise LLMError("Empty choices from OpenRouter API.")
            return choices[0]["message"]["content"]

        raise LLMError(f"Unsupported LLM provider: {self.provider}")

    @staticmethod
    def _extract_json(text: str) -> str:
        stripped = text.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            if len(lines) >= 3:
                stripped = "\n".join(lines[1:-1]).strip()
        return stripped
