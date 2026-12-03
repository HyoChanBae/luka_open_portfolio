import logging

from langgraph.graph import END, START, StateGraph

from app.config.settings import get_trading_bot_id
from app.graphs.trading_buy1 import _normalize_symbol
from app.graphs.trading_buy5 import (
    TradingBuy5State,
    load_report,
    parse_macro_context,
    should_buy,
)
from app.jev.pick import GATE_RECORD, evaluate_pick, trade_reason
from app.macro.kr_sector_universe import build_kr_candidates
from app.repositories.report_repository import (
    save_bot_trade_senario,
    save_stock_order_senario,
    save_stock_pick_senario,
    update_bot_trade_price_senario,
)
from app.stock_order.buy import ORDER_QUANTITY, _fetch_buy_price, ka


logger = logging.getLogger(__name__)


def _empty_pick(**overrides):
    base = {
        "pick_id": None,
        "trade_id": None,
        "symbol": "",
        "stock_name": "",
        "reason": "",
        "candidates": [],
        "jev_model": "",
        "should_open": None,
        "choice_confidence": None,
        "conviction": None,
        "choice_key": "",
        "choice_probabilities": {},
        "gate_action": "",
        "skip_reason": "",
        "jev_raw": {},
    }
    base.update(overrides)
    return base


def pick_stock(state: TradingBuy5State):
    report_text = state.get("report_text") or ""
    if not report_text:
        logger.warning("[node2] MACRO 리포트가 없어 종목을 뽑지 않습니다")
        return _empty_pick(skip_reason="MACRO 리포트 없음")

    context = parse_macro_context(state.get("market_context"))
    regime = context.get("regime") or {}
    if regime.get("key") == "UNRESOLVED":
        logger.warning("[node2] 매크로 판정 보류라 Jev를 호출하지 않습니다")
        return _empty_pick(
            reason="매크로 판정 보류",
            skip_reason="매크로 판정 보류",
            gate_action="",
        )

    candidates = build_kr_candidates(context.get("sector_scores") or [])
    if not candidates:
        logger.warning("[node2] 국내 후보 유니버스가 비어 있습니다")
        return _empty_pick(skip_reason="국내 후보 없음")

    decision = evaluate_pick(
        report_text,
        context,
        candidates,
        via=state.get("jev_via") or None,
    )
    picked = decision.get("picked")
    reason = decision.get("reason") or ""

    if decision.get("gate_action") != GATE_RECORD or not picked:
        logger.info("[node2] Jev 게이트 skip reason=%s", decision.get("skip_reason"))
        return _empty_pick(
            reason=reason,
            candidates=candidates,
            jev_model=decision.get("jev_model") or "",
            should_open=decision.get("should_open"),
            choice_confidence=decision.get("choice_confidence"),
            conviction=decision.get("conviction"),
            choice_key=decision.get("choice_key") or "",
            choice_probabilities=decision.get("choice_probabilities") or {},
            gate_action=decision.get("gate_action") or "",
            skip_reason=decision.get("skip_reason") or "",
            jev_raw=decision.get("jev_raw") or {},
        )

    symbol = _normalize_symbol(picked["code"])
    stock_name = picked["name"]

    bot_id = get_trading_bot_id("TRADING_BUY5_BOT_ID")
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
        select_reason=trade_reason(reason),
        buy_price=buy_price,
    )

    logger.info(
        "[node2] Jev 시나리오 추천 %s (%s) pick_id=%s trade_id=%s noul=%s conf=%s",
        symbol,
        stock_name,
        pick_id,
        trade_id,
        decision.get("should_open"),
        decision.get("choice_confidence"),
    )
    return {
        "pick_id": pick_id,
        "trade_id": trade_id,
        "symbol": symbol,
        "stock_name": stock_name,
        "reason": reason,
        "candidates": candidates,
        "jev_model": decision.get("jev_model") or "",
        "should_open": decision.get("should_open"),
        "choice_confidence": decision.get("choice_confidence"),
        "conviction": decision.get("conviction"),
        "choice_key": decision.get("choice_key") or "",
        "choice_probabilities": decision.get("choice_probabilities") or {},
        "gate_action": GATE_RECORD,
        "skip_reason": "",
        "jev_raw": decision.get("jev_raw") or {},
    }


def place_order(state: TradingBuy5State):
    symbol = state["symbol"]
    logger.info("[buy] Jev 시나리오 기록 %s (실주문 없음)", symbol)

    ka.auth(svr="prod", product="01")
    buy_price = _fetch_buy_price(symbol)
    order = {
        "symbol": symbol,
        "quantity": ORDER_QUANTITY,
        "buy_price": buy_price,
        "success": True,
        "simulated": True,
        "message": "시나리오 기록 (실주문 없음)",
        "jev": {
            "model": state.get("jev_model") or "",
            "should_open": state.get("should_open"),
            "choice_confidence": state.get("choice_confidence"),
            "conviction": state.get("conviction"),
            "choice": state.get("choice_key") or "",
            "probabilities": state.get("choice_probabilities") or {},
            "gate_action": state.get("gate_action") or "",
        },
    }

    save_stock_order_senario(
        pick_id=state.get("pick_id"),
        symbol=symbol,
        buy_price=buy_price,
        buy_qty=ORDER_QUANTITY,
        order_success=True,
        order_raw=order,
    )
    trade_id = state.get("trade_id")
    if trade_id and buy_price is not None:
        update_bot_trade_price_senario(trade_id, buy_price)

    return {"orders": [order]}


builder = StateGraph(TradingBuy5State)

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
