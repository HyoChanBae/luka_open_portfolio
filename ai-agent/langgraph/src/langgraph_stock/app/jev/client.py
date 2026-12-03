"""Client for the TypeSafe Jev Decision API, which returns typed Choice, Score, and Noul results."""

from __future__ import annotations

import logging
from typing import Any

import requests

from app.config import settings


logger = logging.getLogger(__name__)


class JevError(RuntimeError):
    """Raised when a Jev request fails or returns an unexpected format."""


def decide(
    state: Any,
    questions: dict[str, dict],
    *,
    model: str | None = None,
    via: str | None = None,
) -> dict:
    """Send state and typed questions in one request and return answers, model, and usage.

    Pass via="openrouter" to call OpenRouter System One (`/api/v1/systemone`)
    with OPENROUTER_API_KEY. The request fields and answers format match TypeSafe decide.
    """
    if via == "openrouter":
        api_key = settings.OPENROUTER_API_KEY
        if not api_key:
            raise JevError("OPENROUTER_API_KEY 가 없습니다")
        url = settings.OPENROUTER_JEV_URL
        resolved_model = model or settings.OPENROUTER_JEV_MODEL
    else:
        api_key = settings.JEV_API_KEY
        if not api_key:
            raise JevError("TYPESAFE_API_KEY 또는 JEV_API_KEY 가 없습니다")
        url = settings.JEV_API_URL
        if not url:
            raise JevError("JEV_API_URL을 설정하세요")
        resolved_model = model or settings.JEV_MODEL

    payload = {
        "model": resolved_model,
        "state": state,
        "questions": questions,
    }
    logger.info(
        "[Jev] POST %s model=%s questions=%s",
        url,
        payload["model"],
        list(questions),
    )

    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=settings.JEV_TIMEOUT_SEC,
        )
    except requests.RequestException as exc:
        raise JevError(f"Jev 요청 실패: {exc}") from exc

    if response.status_code >= 400:
        body = (response.text or "")[:500]
        raise JevError(f"Jev HTTP {response.status_code}: {body}")

    try:
        data = response.json()
    except ValueError as exc:
        raise JevError("Jev 응답이 JSON이 아닙니다") from exc

    answers = _extract_answers(data)
    resolved_model = data.get("model") or payload["model"]
    usage = data.get("usage") or {}
    logger.info(
        "[Jev] model=%s usage=%s",
        resolved_model,
        {key: usage.get(key) for key in ("input_tokens", "cost_usd", "credits_remaining_usd") if key in usage},
    )
    return {
        "model": resolved_model,
        "answers": answers,
        "usage": usage,
        "raw": data,
    }


def _extract_answers(data: dict) -> dict:
    answers = data.get("answers")
    if isinstance(answers, dict):
        return answers
    nested = data.get("data")
    if isinstance(nested, dict) and isinstance(nested.get("answers"), dict):
        return nested["answers"]
    raise JevError("Jev 응답에 answers 가 없습니다")
