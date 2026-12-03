import logging

from langgraph.graph import END, START, StateGraph

from app.chains.stock_pick_chain3 import stock_pick_chain3
from app.config.settings import get_trading_bot_id
from app.graphs.trading_buy1 import _normalize_symbol, should_buy
from app.graphs.trading_buy1_senario import place_order
from app.graphs.trading_buy3 import (
    TradingBuy3State,
    load_report,
)
from app.repositories.report_repository import (
    save_bot_trade_senario,
    save_stock_pick_senario,
)
from app.stocks.name_resolve import resolve_stock_by_name
from app.stock_order.buy import _fetch_buy_price, ka


logger = logging.getLogger(__name__)


def _empty_pick():
    return {
        "pick_id": None,
        "trade_id": None,
        "symbol": "",
        "stock_name": "",
        "reason": "",
    }


def pick_stock(state: TradingBuy3State):
    report_text = state.get("report_text") or ""
    if not report_text:
        logger.warning("[node2] MACRO 리포트가 없어 종목을 뽑지 않습니다")
        return _empty_pick()

    pick = stock_pick_chain3.invoke({"report_text": report_text})
    stock_name = (pick.stock_name or "").strip()
    reason = (pick.reason or "").strip()

    if not stock_name:
        logger.warning("[node2] 리포트 근거가 약해 종목을 고르지 않았습니다")
        return {**_empty_pick(), "reason": reason}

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

    bot_id = get_trading_bot_id("TRADING_BUY3_BOT_ID")
    ka.auth(svr="prod", product="01")
    buy_price = _fetch_buy_price(symbol)
    if buy_price is None:
        logger.warning("[node2] 현재가 조회 실패 symbol=%s", symbol)
    else:
        logger.info("[node2] 현재가 %s symbol=%s", buy_price, symbol)

    pick_id = save_stock_pick_senario(
        report_id=state.get("report_id"),
        symbol=symbol,
        stock_name=stock_name,
        reason=reason,
    )
    trade_id = save_bot_trade_senario(
        bot_id=bot_id,
        symbol=symbol,
        symbol_name=stock_name,
        select_reason=reason,
        buy_price=buy_price,
    )

    logger.info(
        "[node2] 시나리오 추천 종목 %s (%s) pick_id=%s trade_id=%s price=%s macro_id=%s",
        symbol,
        stock_name,
        pick_id,
        trade_id,
        buy_price,
        state.get("report_id"),
    )
    return {
        "pick_id": pick_id,
        "trade_id": trade_id,
        "symbol": symbol,
        "stock_name": stock_name,
        "reason": reason,
    }


builder = StateGraph(TradingBuy3State)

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
