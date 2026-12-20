"""Shared Gemini API helper using the official google-genai SDK."""

import json
import re
import time
from typing import Any

from app.config import get_settings


class GeminiNotConfiguredError(RuntimeError):
    """Raised when GEMINI_API_KEY is missing."""


def _is_transient_error(exc: Exception) -> bool:
    msg = str(exc).upper()
    return any(tok in msg for tok in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "OVERLOADED", "TIMEOUT"))


def generate_text(prompt: str, system_instruction: str | None = None, temperature: float = 0.3) -> str:
    settings = get_settings()
    if not settings.has_gemini:
        raise GeminiNotConfiguredError(
            "GEMINI_API_KEY is not configured. Set it in backend/.env to enable live AI generation."
        )

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    config = types.GenerateContentConfig(
        temperature=temperature,
        system_instruction=system_instruction,
    )

    candidate_models = [settings.gemini_model]
    for fallback in ("gemini-2.5-flash", "gemini-flash-latest"):
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    last_exc: Exception | None = None
    for model_name in candidate_models:
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=config,
                )
                return (response.text or "").strip()
            except Exception as exc:
                last_exc = exc
                if _is_transient_error(exc) and attempt == 0:
                    time.sleep(0.4)
                    continue
                if _is_transient_error(exc) or "404" in str(exc) or "NOT_FOUND" in str(exc).upper():
                    break
                raise

    raise RuntimeError(
        "Gemini is temporarily busy (high demand / 503). Please wait a few seconds and try again."
    ) from last_exc


def extract_json_payload(raw_text: str) -> Any:
    """Safely parse JSON from LLM text, stripping markdown code fences if present."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    return json.loads(cleaned)


def generate_json(prompt: str, system_instruction: str | None = None, temperature: float = 0.2) -> Any:
    raw = generate_text(prompt, system_instruction=system_instruction, temperature=temperature)
    return extract_json_payload(raw)
