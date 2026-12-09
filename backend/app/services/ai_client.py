"""Thin wrapper around the OpenAI SDK. All provider credentials stay server-side."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from app.core.config import get_settings


class AIProviderError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


@lru_cache
def get_openai_client():  # pragma: no cover - requires network credentials
    from openai import OpenAI

    s = get_settings()
    return OpenAI(
        api_key=s.openai_api_key,
        base_url=s.openai_base_url or None,
        timeout=s.openai_timeout_seconds,
        max_retries=s.openai_max_retries,  # bounded retries with backoff for transient errors
    )


def describe_provider_error(exc: Exception) -> AIProviderError:
    """Map SDK exceptions to user-safe messages (never echo keys or payloads)."""
    name = type(exc).__name__
    mapping = {
        "AuthenticationError": ("ai_auth_failed", "The AI provider rejected the API key. Check OPENAI_API_KEY."),
        "PermissionDeniedError": ("ai_permission_denied", "The API key cannot use the configured model."),
        "NotFoundError": ("ai_model_not_found", "The configured AI model was not found. Check the model settings."),
        "RateLimitError": ("ai_rate_limited", "The AI provider rate limit or quota was reached. Try again later."),
        "APITimeoutError": ("ai_timeout", "The AI provider timed out. Try again."),
        "APIConnectionError": ("ai_unreachable", "The AI provider could not be reached. Check network access."),
        "BadRequestError": ("ai_bad_request", "The AI provider rejected the request."),
    }
    code, message = mapping.get(name, ("ai_error", "The AI provider returned an error."))
    return AIProviderError(code, message)


def chat_json(
    model: str,
    system: str,
    user_content: str | list[dict[str, Any]],
    temperature: float = 0.6,
    max_tokens: int = 2500,
) -> dict[str, Any]:  # pragma: no cover - requires network credentials
    """Call a chat model in JSON mode and return the parsed object."""
    client = get_openai_client()
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user_content}],
            response_format={"type": "json_object"},
            temperature=temperature,
            max_tokens=max_tokens,
        )
    except Exception as exc:
        raise describe_provider_error(exc) from exc
    text = (resp.choices[0].message.content or "").strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AIProviderError("ai_invalid_json", "The AI model returned malformed JSON.") from exc
    if not isinstance(data, dict):
        raise AIProviderError("ai_invalid_json", "The AI model returned an unexpected JSON shape.")
    return data
