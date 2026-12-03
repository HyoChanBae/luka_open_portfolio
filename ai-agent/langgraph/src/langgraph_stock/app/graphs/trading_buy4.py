import logging
from typing import TypedDict

from app.graphs.trading_buy2 import should_buy  # noqa: F401  Reused by the service
from app.repositories.report_repository import fetch_latest_macro_report


logger = logging.getLogger(__name__)


class TradingBuy4State(TypedDict):
    report_id: int | None
    report_text: str
    report_created_at: str | None
    pick_id: int | None
    trade_id: int | None
    symbol: str
    stock_name: str
    reason: str
    orders: list[dict]


def load_report(state: TradingBuy4State):
    report = fetch_latest_macro_report()

    if not report:
        logger.warning("[node1] MACRO 리포트가 없습니다")
        return {
            "report_id": None,
            "report_text": "",
            "report_created_at": None,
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
    }
