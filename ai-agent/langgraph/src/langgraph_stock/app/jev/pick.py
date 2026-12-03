"""Evaluate the macro state with Jev Choice, Noul, and Score before recording a scenario."""

from __future__ import annotations

import json
import logging
from typing import Any

from app.config import settings
from app.jev.client import JevError, decide
from app.macro.kr_sector_universe import ABSTAIN_KEY


logger = logging.getLogger(__name__)

GATE_RECORD = "record"
GATE_SKIP = "skip"

CONVICTION_LEVELS = [
    "지금은 관망. 시나리오 매수도 기록하지 않음",
    "근거가 약함. 기록할지 망설이는 수준",
    "매크로와 후보가 맞음. 시나리오 1주 기록할 만함",
    "국면·섹터·종목이 잘 맞음. 확신이 높은 기록",
]


def build_jev_state(
    report_text: str,
    context: dict,
    candidates: list[dict],
) -> dict:
    regime = context.get("regime") or {}
    missing = context.get("missing") or []
    top_sectors = (context.get("sector_scores") or [])[:8]
    return {
        "task": (
            "한국 주식 시나리오 매수 판단. 실주문이 아니다. "
            "후보 키 중에서만 고르고, 살 자리가 아니면 abstain."
        ),
        "regime": {
            "key": regime.get("key"),
            "name": regime.get("name"),
            "summary": regime.get("summary"),
            "growth_score": regime.get("growth_score"),
            "inflation_score": regime.get("inflation_score"),
            "confidence": regime.get("confidence"),
            "caveats": regime.get("caveats") or [],
            "modifiers": [
                item.get("label") for item in (regime.get("modifiers") or []) if item.get("label")
            ],
        },
        "missing_axes": missing,
        "top_sectors": [
            {
                "key": item.get("sector_key"),
                "sector": item.get("sector"),
                "macro_score": item.get("macro_score"),
                "drivers": item.get("drivers") or [],
                "headwinds": item.get("headwinds") or [],
            }
            for item in top_sectors
        ],
        "candidates": [
            {
                "key": item["key"],
                "name": item["name"],
                "code": item["code"],
                "sector": item.get("sector"),
                "macro_score": item.get("macro_score"),
            }
            for item in candidates
        ],
        "report": (report_text or "")[:4000],
    }


def build_jev_questions(candidates: list[dict]) -> dict[str, dict]:
    criteria: dict[str, str] = {}
    for item in candidates:
        score = item.get("macro_score")
        score_text = f"{score}/30" if score is not None else "점수 없음"
        criteria[item["key"]] = (
            f"{item['name']} ({item['code']}) — {item.get('sector') or '-'} 섹터, "
            f"매크로 {score_text}"
        )
    criteria[ABSTAIN_KEY] = (
        "지금은 사지 않음. 판정 보류, 위험회피, 후보가 국면과 안 맞거나 확신이 분산됨"
    )

    return {
        "pick": {
            "type": "choice",
            "instructions": (
                "후보 한국 주식 중 지금 매크로 국면에 가장 잘 맞는 1개를 고른다. "
                "반드시 criteria의 키 중 하나만 고른다. "
                "국면이 애매하거나 살 자리가 아니면 abstain."
            ),
            "criteria": criteria,
        },
        "should_open": {
            "type": "noul",
            "instructions": (
                "지금 이 매크로 국면에서 후보 중 하나를 시나리오 매수로 기록할 자리인가? "
                "실주문은 아니지만, 실제 매수해도 될 만큼 국면·섹터·종목이 맞는 경우에만 yes에 가깝게. "
                "판정 보류, 위험회피, 후보 충돌, 확률 분산이면 no에 가깝게."
            ),
            "criteria": {
                "true": "시나리오 매수를 기록할 자리",
                "false": "관망. 기록하지 않음",
            },
        },
        "conviction": {
            "type": "score",
            "instructions": "이 선택으로 시나리오 매수를 기록할 확신 강도.",
            "criteria": CONVICTION_LEVELS,
        },
    }


def evaluate_pick(
    report_text: str,
    context: dict,
    candidates: list[dict],
    *,
    via: str | None = None,
) -> dict:
    """Call Jev once and return the gate result. Skip the pick if the request fails.

    Pass via="openrouter" to call System One with the OpenRouter key.
    """
    try:
        result = decide(
            state=build_jev_state(report_text, context, candidates),
            questions=build_jev_questions(candidates),
            via=via,
        )
    except JevError as exc:
        logger.warning("[JevPick] 호출 실패: %s", exc)
        return _skip_result(reason=str(exc), candidates=candidates)

    answers = result["answers"]
    choice_ans = answers.get("pick") or {}
    noul_ans = answers.get("should_open") or {}
    score_ans = answers.get("conviction") or {}

    choice_key = str(choice_ans.get("choice") or "").strip()
    probabilities = choice_ans.get("probabilities") or {}
    choice_confidence = _as_float(choice_ans.get("confidence"))
    should_open = _as_float(noul_ans.get("noul"))
    conviction = _as_float(score_ans.get("score"))
    by_key = {item["key"]: item for item in candidates}

    skip_reason = _gate_skip_reason(
        choice_key=choice_key,
        by_key=by_key,
        should_open=should_open,
        choice_confidence=choice_confidence,
        conviction=conviction,
    )
    picked = by_key.get(choice_key) if choice_key != ABSTAIN_KEY else None
    gate_action = GATE_SKIP if skip_reason else GATE_RECORD

    logger.info(
        "[JevPick] gate=%s pick=%s noul=%.2f conf=%.2f conviction=%.2f",
        gate_action,
        choice_key or "-",
        should_open,
        choice_confidence,
        conviction,
    )

    return {
        "gate_action": gate_action,
        "skip_reason": skip_reason,
        "jev_model": result.get("model") or "",
        "should_open": should_open,
        "choice_confidence": choice_confidence,
        "conviction": conviction,
        "choice_key": choice_key,
        "choice_probabilities": _float_map(probabilities),
        "picked": picked,
        "jev_raw": {
            "model": result.get("model"),
            "answers": answers,
            "usage": result.get("usage") or {},
        },
        "candidates": candidates,
        "reason": build_reason(
            context=context,
            picked=picked,
            choice_key=choice_key,
            should_open=should_open,
            choice_confidence=choice_confidence,
            conviction=conviction,
            probabilities=probabilities,
            gate_action=gate_action,
            skip_reason=skip_reason,
            model=result.get("model") or "",
        ),
    }


def _gate_skip_reason(
    *,
    choice_key: str,
    by_key: dict[str, dict],
    should_open: float,
    choice_confidence: float,
    conviction: float,
) -> str:
    if not choice_key:
        return "Jev가 종목을 고르지 않음"
    if choice_key == ABSTAIN_KEY:
        return "Jev가 abstain을 선택"
    if choice_key not in by_key:
        return f"후보에 없는 키를 선택: {choice_key}"
    if should_open < settings.JEV_NOUL_OPEN:
        return (
            f"매수확률 {should_open:.2f} < {settings.JEV_NOUL_OPEN:.2f}"
        )
    if choice_confidence < settings.JEV_CHOICE_CONFIDENCE:
        return (
            f"선택신뢰 {choice_confidence:.2f} < {settings.JEV_CHOICE_CONFIDENCE:.2f}"
        )
    if conviction < settings.JEV_CONVICTION_MIN:
        return (
            f"확신 {conviction:.2f} < {settings.JEV_CONVICTION_MIN:.2f}"
        )
    return ""


def build_reason(
    *,
    context: dict,
    picked: dict | None,
    choice_key: str,
    should_open: float,
    choice_confidence: float,
    conviction: float,
    probabilities: dict,
    gate_action: str,
    skip_reason: str,
    model: str,
) -> str:
    regime = (context.get("regime") or {}).get("name") or "-"
    if picked:
        headline = f"Jev 선택: {picked['name']}({picked['code']})"
    elif choice_key == ABSTAIN_KEY:
        headline = "Jev 선택: 관망(abstain)"
    else:
        headline = f"Jev 선택: {choice_key or '없음'}"

    top = _top_probabilities(probabilities, limit=4)
    lines = [
        headline,
        f"국면 {regime} | 매수확률 {should_open:.2f} | 선택신뢰 {choice_confidence:.2f} | 확신 {conviction:.1f}/3",
        f"게이트 {gate_action}" + (f" ({skip_reason})" if skip_reason else ""),
        f"상위확률: {top}" if top else "상위확률: 없음",
        f"모델 {model or '-'}",
    ]
    payload = {
        "model": model,
        "gate_action": gate_action,
        "should_open": should_open,
        "choice_confidence": choice_confidence,
        "conviction": conviction,
        "choice": choice_key,
        "probabilities": _float_map(probabilities),
        "skip_reason": skip_reason or None,
    }
    return "\n".join(lines) + "\n---\n" + json.dumps(payload, ensure_ascii=False)


def trade_reason(reason: str) -> str:
    """Fit the reason within the 1,000-character BOT_TRADE_SENARIO SELECT_REASON limit."""
    prose = (reason or "").split("\n---\n", 1)[0].strip()
    return prose[:1000]


def _skip_result(*, reason: str, candidates: list[dict]) -> dict:
    return {
        "gate_action": GATE_SKIP,
        "skip_reason": reason,
        "jev_model": "",
        "should_open": None,
        "choice_confidence": None,
        "conviction": None,
        "choice_key": "",
        "choice_probabilities": {},
        "picked": None,
        "jev_raw": {},
        "candidates": candidates,
        "reason": reason,
    }


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _float_map(values: dict | None) -> dict[str, float]:
    result: dict[str, float] = {}
    for key, value in (values or {}).items():
        result[str(key)] = _as_float(value)
    return result


def _top_probabilities(probabilities: dict, limit: int = 4) -> str:
    ranked = sorted(
        ((str(key), _as_float(value)) for key, value in (probabilities or {}).items()),
        key=lambda item: item[1],
        reverse=True,
    )[:limit]
    if not ranked:
        return ""
    return ", ".join(f"{key}={value:.2f}" for key, value in ranked)
