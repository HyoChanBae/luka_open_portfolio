import logging
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.chains.stock_pick_chain import stock_pick_chain
from app.config.settings import get_trading_bot_id
from app.repositories.report_repository import (
    fetch_latest_market_report,
    save_bot_trade,
    save_stock_order,
    save_stock_pick,
    update_bot_trade_price,
)
from app.stocks.name_resolve import resolve_stock_by_name
from app.stock_order.buy import place_buy_order


logger = logging.getLogger(__name__)


class TradingBuy1State(TypedDict):
    report_id: int | None
    report_text: str
    pick_id: int | None
    trade_id: int | None
    symbol: str
    stock_name: str
    reason: str
    orders: list[dict]


def _normalize_symbol(symbol: str) -> str:
    code = str(symbol or "").strip().upper()
    if code.startswith("A") and code[1:].isdigit():
        code = code[1:]
    if code.isdigit():
        return code.zfill(6)
    return code


def _is_kr_code(symbol: str) -> bool:
    return len(symbol) == 6 and symbol.isdigit()


def load_report(state: TradingBuy1State):
    report = fetch_latest_market_report()

    if not report:
        logger.warning("[node1] 읽을 시장 리포트가 없습니다")
        return {
            "report_id": None,
            "report_text": "",
        }

    logger.info("[node1] MARKET_REPORTS id=%s 로드", report["id"])
    return {
        "report_id": report["id"],
        "report_text": report["report"] or "",
    }


def pick_stock(state: TradingBuy1State):
    report_text = state.get("report_text") or ""
    if not report_text:
        logger.warning("[node2] 리포트 본문이 없어 종목을 뽑지 않습니다")
        return {
            "pick_id": None,
            "trade_id": None,
            "symbol": "",
            "stock_name": "",
            "reason": "",
        }
    pick = stock_pick_chain.invoke({"report_text": report_text})
    stock_name = (pick.stock_name or "").strip()
    reason = (pick.reason or "").strip()

    master = resolve_stock_by_name(stock_name)
    if not master:
        logger.warning("[node2] STOCK_MASTER에서 종목코드를 찾지 못함 name=%s", stock_name)
        return {
            "pick_id": None,
            "trade_id": None,
            "symbol": "",
            "stock_name": stock_name,
            "reason": reason,
        }

    symbol = _normalize_symbol(master["short_code"])
    stock_name = master["stock_name"]
    logger.info(
        "[node2] LLM name=%s → code=%s official=%s match=%s",
        pick.stock_name,
        symbol,
        stock_name,
        master.get("match_type"),
    )

    bot_id = get_trading_bot_id("TRADING_BUY1_BOT_ID")
    pick_id = save_stock_pick(
        report_id=state.get("report_id"),
        symbol=symbol,
        stock_name=stock_name,
        reason=reason,
    )
    trade_id = save_bot_trade(
        bot_id=bot_id,
        symbol=symbol,
        symbol_name=stock_name,
        select_reason=reason,
    )

    logger.info(
        "[node2] 추천 종목 %s (%s) pick_id=%s trade_id=%s",
        symbol,
        stock_name,
        pick_id,
        trade_id,
    )
    return {
        "pick_id": pick_id,
        "trade_id": trade_id,
        "symbol": symbol,
        "stock_name": stock_name,
        "reason": reason,
    }


def should_buy(state: TradingBuy1State) -> Literal["place_order", "end"]:
    symbol = _normalize_symbol(state.get("symbol") or "")
    if _is_kr_code(symbol):
        return "place_order"
    logger.info("[route] 종목코드가 유효하지 않아 매수 생략: %s", symbol)
    return "end"


def place_order(state: TradingBuy1State):
    symbol = state["symbol"]
    logger.info("[buy] 추천 종목 %s 시장가 매수", symbol)
    order = place_buy_order(symbol)

    save_stock_order(
        pick_id=state.get("pick_id"),
        symbol=symbol,
        buy_price=order.get("buy_price"),
        buy_qty=order.get("quantity"),
        order_success=order.get("success"),
        order_raw=order,
    )
    trade_id = state.get("trade_id")
    if trade_id:
        update_bot_trade_price(trade_id, order.get("buy_price"))

    return {
        "orders": [order],
    }


builder = StateGraph(TradingBuy1State)

builder.add_node("load_report", load_report)
builder.add_node("pick_stock", pick_stock)
builder.add_node("place_order", place_order)

builder.add_edge(START, "load_report")
builder.add_edge("load_report", "pick_stock")
builder.add_conditional_edges(
    "pick_stock",
    should_buy,
    {
        "place_order": "place_order",
        "end": END,
    },
)
builder.add_edge("place_order", END)

graph = builder.compile()
