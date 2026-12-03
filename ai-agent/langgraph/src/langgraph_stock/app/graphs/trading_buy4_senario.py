import logging

from langgraph.graph import END, START, StateGraph

from app.chains.stock_pick_chain4 import overseas_stock_pick_chain4
from app.config.settings import get_trading_bot_id
from app.graphs.trading_buy2 import _normalize_ticker, should_buy
from app.graphs.trading_buy2_senario import place_order
from app.graphs.trading_buy4 import (
    TradingBuy4State,
    load_report,
)
from app.repositories.report_repository import (
    save_bot_trade_senario,
    save_stock_pick_senario,
)
from app.stock_order.buy_overseas import (
    fetch_yahoo_price,
    fetch_yahoo_stock_name,
)


logger = logging.getLogger(__name__)


def _empty_pick():
    return {
        "pick_id": None,
        "trade_id": None,
        "symbol": "",
        "stock_name": "",
        "reason": "",
    }


def pick_stock(state: TradingBuy4State):
    report_text = state.get("report_text") or ""
    if not report_text:
        logger.warning("[node2] MACRO 리포트가 없어 종목을 뽑지 않습니다")
        return _empty_pick()

    pick = overseas_stock_pick_chain4.invoke({"report_text": report_text})
    symbol = _normalize_ticker(pick.symbol)
    stock_name = (pick.stock_name or "").strip()
    reason = (pick.reason or "").strip()

    if not symbol:
        logger.warning("[node2] 리포트 근거가 약해 종목을 고르지 않았습니다")
        return {**_empty_pick(), "reason": reason}

    yahoo_name = fetch_yahoo_stock_name(symbol)
    if yahoo_name:
        if stock_name and stock_name != yahoo_name:
            logger.warning(
                "[node2] 종목명 불일치 ticker=%s LLM=%s yfinance=%s",
                symbol,
                stock_name,
                yahoo_name,
            )
        stock_name = yahoo_name
    else:
        logger.warning("[node2] yfinance 종목명 없음 ticker=%s", symbol)

    bot_id = get_trading_bot_id("TRADING_BUY4_BOT_ID")
    buy_price = fetch_yahoo_price(symbol)
    if buy_price is None:
        logger.warning("[node2] 현재가 조회 실패 ticker=%s", symbol)
    else:
        logger.info("[node2] 현재가 %s ticker=%s", buy_price, symbol)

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


builder = StateGraph(TradingBuy4State)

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
