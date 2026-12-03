import json
import logging
from typing import Literal, TypedDict

from app.config import settings  # noqa: F401  Load environment variables
from app.graphs.trading_buy1 import _is_kr_code, _normalize_symbol
from app.jev.pick import GATE_RECORD
from app.repositories.report_repository import fetch_latest_macro_report


logger = logging.getLogger(__name__)


class TradingBuy5State(TypedDict, total=False):
    report_id: int | None
    report_text: str
    report_created_at: str | None
    market_context: str
    pick_id: int | None
    trade_id: int | None
    symbol: str
    stock_name: str
    reason: str
    orders: list[dict]
    candidates: list[dict]
    jev_model: str
    should_open: float | None
    choice_confidence: float | None
    conviction: float | None
    choice_key: str
    choice_probabilities: dict
    gate_action: str
    skip_reason: str
    jev_raw: dict


def parse_macro_context(raw: str | None) -> dict:
    text = (raw or "").strip()
    if not text:
        return {}
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        logger.warning("[Buy5] MARKET_CONTEXT JSON 파싱 실패")
        return {}
    return data if isinstance(data, dict) else {}


def load_report(state: TradingBuy5State):
    report = fetch_latest_macro_report()

    if not report:
        logger.warning("[node1] MACRO 리포트가 없습니다")
        return {
            "report_id": None,
            "report_text": "",
            "report_created_at": None,
            "market_context": "",
        }

    logger.info(
        "[node1] MACRO report id=%s created_at=%s",
        report["id"],
        report.get("created_at"),
    )
    return {
        "report_id": report["id"],
        "report_text": report["report"] or "",
        "report_created_at": report.get("created_at"),
        "market_context": report.get("market_context") or "",
    }


def should_buy(state: TradingBuy5State) -> Literal["place_order", "end"]:
    symbol = _normalize_symbol(state.get("symbol") or "")
    gate_action = state.get("gate_action") or ""
    if _is_kr_code(symbol) and gate_action == GATE_RECORD:
        return "place_order"
    logger.info(
        "[route] Jev 게이트 미통과라 시나리오 기록을 생략: symbol=%s gate=%s reason=%s",
        symbol or "-",
        gate_action or "-",
        state.get("skip_reason") or "-",
    )
    return "end"
