import logging

from app.config import settings
from app.graphs.trading_buy5 import load_report, parse_macro_context, should_buy
from app.graphs.trading_buy5_senario import pick_stock, place_order
from app.jev.pick import trade_reason
from app.repositories.report_repository import update_bot_trade_price_senario
from app.stock_order.buy import ORDER_QUANTITY, _fetch_buy_price, ka


logger = logging.getLogger(__name__)


def _empty_state():
    return {
        "report_id": None,
        "report_text": "",
        "report_created_at": None,
        "market_context": "",
        "pick_id": None,
        "trade_id": None,
        "symbol": "",
        "stock_name": "",
        "reason": "",
        "orders": [],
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


def _fmt_prob(value: float | None) -> str:
    return f"{value:.2f}" if value is not None else "-"


def _print_skip(state: dict) -> None:
    print("\n===== Jev 게이트 보류 (시나리오 기록 없음) =====")
    print(f"사유     : {state.get('skip_reason') or state.get('reason') or '-'}")
    print(f"모델     : {state.get('jev_model') or '-'}")
    print(
        "매수확률 : "
        f"{_fmt_prob(state.get('should_open'))}  (기준 ≥ {settings.JEV_NOUL_OPEN:.2f})"
    )
    print(
        "선택신뢰 : "
        f"{_fmt_prob(state.get('choice_confidence'))}  (기준 ≥ {settings.JEV_CHOICE_CONFIDENCE:.2f})"
    )
    print(
        "확신     : "
        f"{_fmt_prob(state.get('conviction'))}  (기준 ≥ {settings.JEV_CONVICTION_MIN:.2f})"
    )
    _print_probabilities(state.get("choice_probabilities") or {}, state.get("candidates") or [])


def _print_probabilities(probabilities: dict, candidates: list[dict]) -> None:
    if not probabilities:
        return
    names = {item["key"]: item["name"] for item in candidates}
    ranked = sorted(probabilities.items(), key=lambda item: item[1], reverse=True)[:6]
    print("후보 확률:")
    for key, value in ranked:
        label = names.get(key, key)
        print(f"  {label} ({key}): {value:.2f}")


def ask_confirm(
    symbol: str,
    stock_name: str,
    reason: str,
    price: float | None,
    report_id: int | None,
    report_created_at: str | None,
    state: dict,
) -> bool:
    context = parse_macro_context(state.get("market_context"))
    regime = (context.get("regime") or {}).get("name") or "-"
    price_text = f"{price:,.0f}원" if price is not None else "조회 실패"
    print("\n===== 시나리오 기록 확인 (Jev/RLCD · 국내) =====")
    print(f"매크로   : id={report_id or '-'} / {report_created_at or '-'}")
    print(f"국면     : {regime}")
    print(f"종목코드 : {symbol}")
    print(f"종목명   : {stock_name or '-'}")
    print(f"현재가   : {price_text}")
    print(f"수량     : {ORDER_QUANTITY}주 (기록만, 실주문 없음)")
    print(f"모델     : {state.get('jev_model') or '-'}")
    print(
        "매수확률 : "
        f"{_fmt_prob(state.get('should_open'))}  (기준 ≥ {settings.JEV_NOUL_OPEN:.2f})"
    )
    print(
        "선택신뢰 : "
        f"{_fmt_prob(state.get('choice_confidence'))}  (기준 ≥ {settings.JEV_CHOICE_CONFIDENCE:.2f})"
    )
    print(
        "확신     : "
        f"{_fmt_prob(state.get('conviction'))}  (기준 ≥ {settings.JEV_CONVICTION_MIN:.2f})"
    )
    _print_probabilities(state.get("choice_probabilities") or {}, state.get("candidates") or [])
    print(f"선정이유 : {trade_reason(reason) or '-'}")
    answer = input("시나리오에 기록할까요? (예/아니오): ").strip().lower()
    return answer in ("y", "yes", "예", "ㅛ")


def execute_trading_buy5_manual_senario_logic():
    logger.info("[TradingBuy5ManualSenario] start (OpenRouter System One)")
    state = _empty_state()
    state["jev_via"] = "openrouter"
    state.update(load_report(state))
    state.update(pick_stock(state))

    if should_buy(state) != "place_order":
        logger.info("[TradingBuy5ManualSenario] Jev 게이트가 기록을 건너뜁니다")
        _print_skip(state)
        return state

    symbol = state["symbol"]
    stock_name = state.get("stock_name") or ""
    reason = state.get("reason") or ""

    ka.auth(svr="prod", product="01")
    price = _fetch_buy_price(symbol)
    trade_id = state.get("trade_id")
    if trade_id:
        update_bot_trade_price_senario(trade_id, price)

    if not ask_confirm(
        symbol,
        stock_name,
        reason,
        price,
        state.get("report_id"),
        state.get("report_created_at"),
        state,
    ):
        logger.info("[TradingBuy5ManualSenario] 사용자가 시나리오 기록을 취소했습니다")
        print("시나리오 기록을 취소했습니다.")
        return state

    state.update(place_order(state))
    logger.info("[TradingBuy5ManualSenario] completed")
    return state


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    result = execute_trading_buy5_manual_senario_logic()
    print(result)
