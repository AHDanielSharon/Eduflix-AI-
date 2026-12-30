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


def generate_text(prompt: str, system_instruction: str | None = None, temperature: float = 0.3, *, fast_json: bool = False, schema=None) -> str:
    settings = get_settings()
    if not settings.has_gemini:
        raise GeminiNotConfiguredError(
            "GEMINI_API_KEY is not configured. Set it in backend/.env to enable live AI generation."
        )

    from google import genai
    from google.genai import types

    client = genai.Client(
        api_key=settings.gemini_api_key,
        http_options={"api_version": "v1beta", "timeout": 65000 if schema else 12000, "retry_options": {"attempts": 1}} if fast_json else None,
    )

    candidate_models = [settings.gemini_model]
    if fast_json and settings.gemini_model != "gemini-3.1-flash-lite":
        candidate_models.insert(0, "gemini-3.1-flash-lite")
    for fallback in ("gemini-2.5-flash", "gemini-flash-latest"):
        if fallback not in candidate_models:
            candidate_models.append(fallback)

    last_exc: Exception | None = None
    for model_name in candidate_models[:2] if fast_json else candidate_models:
        config = types.GenerateContentConfig(
            temperature=temperature,
            system_instruction=system_instruction,
            response_schema=schema if model_name == candidate_models[0] else None,
            response_mime_type="application/json" if fast_json else None,
            thinking_config=types.ThinkingConfig(thinking_level="LOW")
            if fast_json and model_name.startswith("gemini-3.") else None,
        )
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
                if _is_transient_error(exc) and attempt == 0 and not fast_json:
                    time.sleep(0.4)
                    continue
                if fast_json or _is_transient_error(exc) or "404" in str(exc) or "NOT_FOUND" in str(exc).upper():
                    break
                raise

    code = getattr(last_exc, "code", None)
    message = {
        429: "The AI request limit was reached. Retry after the quota resets.",
        503: "The AI service is temporarily unavailable. Please retry.",
        403: "The AI service denied access. Check the configured API key and model.",
        404: "The configured AI model is unavailable.",
    }.get(code, "The AI request could not be completed. Please retry.")
    raise RuntimeError(message) from last_exc


def extract_json_payload(raw_text: str) -> Any:
    """Safely parse JSON from LLM text, stripping markdown code fences if present."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    return json.loads(cleaned)


def generate_json(prompt: str, system_instruction: str | None = None, temperature: float = 0.2, *, fast_json: bool = False, schema=None) -> Any:
    raw = generate_text(prompt, system_instruction=system_instruction, temperature=temperature, fast_json=fast_json, schema=schema)
    return extract_json_payload(raw)
