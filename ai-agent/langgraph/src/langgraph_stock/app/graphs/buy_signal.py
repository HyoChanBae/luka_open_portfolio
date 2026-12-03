import logging
from datetime import datetime
from typing import Any, TypedDict
from zoneinfo import ZoneInfo

from langgraph.graph import END, START, StateGraph

from app.repositories.buy_signal_repository import save_buy_signal_snapshot


logger = logging.getLogger(__name__)
KST = ZoneInfo("Asia/Seoul")


class BuySignalState(TypedDict, total=False):
    symbol: str
    sp500_price: float
    sp500_ma200: float
    nasdaq_price: float
    nasdaq_ma200: float
    vix: float
    us10y: float
    us10y_20d_avg: float
    sp500_ath: float
    stock_price: float
    stock_52w_high: float
    stock_ma200: float
    stock_ma50: float
    revenue_growth: float
    eps_growth: float
    current_weight: float
    target_weight: float
    cash_ratio: float
    stock_20d_return: float | None
    max_weight: float
    minimum_cash_ratio: float
    portfolio_drawdown: float
    portfolio_data_available: bool
    data_source: str
    data_warnings: list[str]
    as_of: datetime | str | None
    persist: bool
    market_health_score: int
    market_opportunity_score: int
    market_score: int
    stock_score: int
    company_score: int
    portfolio_score: int
    total_score: int
    base_decision: str
    decision: str
    buy_ratio: float
    risk_blocked: bool
    risk_limited: bool
    reasons: list[str]
    risk_reasons: list[str]
    input_data: dict[str, Any]
    snapshot_id: str | None


REQUIRED_NUMERIC_FIELDS = (
    "sp500_price", "sp500_ma200", "nasdaq_price", "nasdaq_ma200",
    "vix", "us10y", "us10y_20d_avg", "sp500_ath", "stock_price",
    "stock_52w_high", "stock_ma200", "stock_ma50", "revenue_growth",
    "eps_growth", "current_weight", "target_weight", "cash_ratio",
)
POSITIVE_FIELDS = (
    "sp500_price", "sp500_ma200", "nasdaq_price", "nasdaq_ma200",
    "sp500_ath", "stock_price", "stock_52w_high", "stock_ma200",
    "stock_ma50", "target_weight",
)


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be numeric")
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be numeric") from exc


def validate_input(state: BuySignalState) -> dict:
    symbol = str(state.get("symbol") or "").strip().upper()
    if not symbol:
        raise ValueError("symbol is required")

    normalized: dict[str, Any] = {"symbol": symbol}
    for field in REQUIRED_NUMERIC_FIELDS:
        if field not in state:
            raise ValueError(f"{field} is required")
        normalized[field] = _number(state[field], field)
    for field in POSITIVE_FIELDS:
        if normalized[field] <= 0:
            raise ValueError(f"{field} must be greater than 0")
    for field in ("current_weight", "cash_ratio"):
        if not 0 <= normalized[field] <= 100:
            raise ValueError(f"{field} must be between 0 and 100")
    if normalized["target_weight"] > 100:
        raise ValueError("target_weight must be between 0 and 100")
    if normalized["vix"] < 0:
        raise ValueError("vix must be greater than or equal to 0")

    normalized["stock_20d_return"] = (
        _number(state["stock_20d_return"], "stock_20d_return")
        if state.get("stock_20d_return") is not None else None
    )
    normalized["max_weight"] = _number(
        state.get("max_weight", normalized["target_weight"]), "max_weight"
    )
    normalized["minimum_cash_ratio"] = _number(
        state.get("minimum_cash_ratio", 10.0), "minimum_cash_ratio"
    )
    normalized["portfolio_drawdown"] = _number(
        state.get("portfolio_drawdown", 0.0), "portfolio_drawdown"
    )
    portfolio_data_available = state.get("portfolio_data_available", True)
    if not isinstance(portfolio_data_available, bool):
        raise ValueError("portfolio_data_available must be boolean")
    normalized["portfolio_data_available"] = portfolio_data_available
    normalized["data_source"] = str(state.get("data_source") or "manual")
    normalized["data_warnings"] = [
        str(warning) for warning in state.get("data_warnings", [])
    ]
    if normalized["max_weight"] <= 0:
        raise ValueError("max_weight must be greater than 0")
    if normalized["max_weight"] > 100:
        raise ValueError("max_weight must be between 0 and 100")
    if not 0 <= normalized["minimum_cash_ratio"] <= 100:
        raise ValueError("minimum_cash_ratio must be between 0 and 100")

    raw_as_of = state.get("as_of")
    if isinstance(raw_as_of, str):
        try:
            parsed = datetime.fromisoformat(raw_as_of.replace("Z", "+00:00"))
            normalized["as_of"] = (
                parsed.astimezone(KST).replace(tzinfo=None)
                if parsed.tzinfo is not None else parsed
            )
        except ValueError as exc:
            raise ValueError("as_of must be an ISO-8601 datetime") from exc
    elif isinstance(raw_as_of, datetime):
        normalized["as_of"] = (
            raw_as_of.astimezone(KST).replace(tzinfo=None)
            if raw_as_of.tzinfo is not None else raw_as_of
        )
    elif raw_as_of is None:
        normalized["as_of"] = datetime.now(KST).replace(tzinfo=None)
    else:
        raise ValueError("as_of must be an ISO-8601 datetime")

    normalized["persist"] = bool(state.get("persist", True))
    normalized["reasons"] = []
    normalized["risk_reasons"] = []
    normalized["input_data"] = {
        key: value for key, value in normalized.items()
        if key not in {"reasons", "risk_reasons", "input_data"}
    }
    logger.info("[validate] symbol=%s input validated", symbol)
    return normalized


def calculate_market_score(state: BuySignalState) -> dict:
    health = 0
    opportunity = 0
    reasons = [*state.get("reasons", [])]

    if state["sp500_price"] > state["sp500_ma200"]:
        health += 5
        reasons.append("S&P500이 200일 이동평균선 위에 있음 (+5)")
    if state["nasdaq_price"] > state["nasdaq_ma200"]:
        health += 5
        reasons.append("Nasdaq이 200일 이동평균선 위에 있음 (+5)")
    if state["vix"] < 20:
        health += 3
        reasons.append(f"VIX가 {state['vix']:.1f}로 안정 구간 (+3)")
    if state["us10y"] <= state["us10y_20d_avg"] + 0.20:
        health += 2
        reasons.append("미국 10년물 금리가 최근 평균 대비 안정적 (+2)")

    drawdown = (state["sp500_price"] / state["sp500_ath"] - 1) * 100
    if drawdown <= -15:
        opportunity = 15
    elif drawdown <= -10:
        opportunity = 10
    elif drawdown <= -5:
        opportunity = 5
    if opportunity:
        reasons.append(f"S&P500이 ATH 대비 {drawdown:.1f}% 조정됨 (+{opportunity})")

    return {
        "market_health_score": health,
        "market_opportunity_score": opportunity,
        "market_score": health + opportunity,
        "reasons": reasons,
    }


def calculate_stock_score(state: BuySignalState) -> dict:
    score = 0
    reasons = [*state.get("reasons", [])]
    drawdown = (state["stock_price"] / state["stock_52w_high"] - 1) * 100

    drawdown_score = 15 if drawdown <= -30 else 10 if drawdown <= -20 else 5 if drawdown <= -10 else 0
    if drawdown_score:
        score += drawdown_score
        reasons.append(
            f"{state['symbol']}가 52주 고점 대비 {drawdown:.1f}% 하락 (+{drawdown_score})"
        )
    if state["stock_price"] >= state["stock_ma200"] * 0.95:
        score += 5
        reasons.append("주가가 200일선의 5% 이내 또는 그 위에 있음 (+5)")
    if state["stock_ma50"] > state["stock_ma200"]:
        score += 5
        reasons.append("50일선이 200일선 위에 있어 장기 상승 추세임 (+5)")

    return_20d = state.get("stock_20d_return")
    not_overextended = (
        return_20d <= 15 if return_20d is not None
        else state["stock_price"] <= state["stock_52w_high"] * 0.95
    )
    if not_overextended:
        score += 5
        reason = (
            f"최근 20일 수익률이 {return_20d:.1f}%로 과열 기준 이하 (+5)"
            if return_20d is not None
            else "52주 고점에서 5% 이상 떨어져 있어 과도한 급등 상태가 아님 (+5)"
        )
        reasons.append(reason)
    return {"stock_score": score, "reasons": reasons}


def _growth_score(value: float) -> int:
    return 10 if value >= 20 else 7 if value >= 10 else 3 if value > 0 else 0


def calculate_company_score(state: BuySignalState) -> dict:
    revenue_score = _growth_score(state["revenue_growth"])
    eps_score = _growth_score(state["eps_growth"])
    reasons = [*state.get("reasons", [])]
    if revenue_score:
        reasons.append(f"매출 성장률 {state['revenue_growth']:.1f}% (+{revenue_score})")
    if eps_score:
        reasons.append(f"EPS 성장률 {state['eps_growth']:.1f}% (+{eps_score})")
    return {"company_score": revenue_score + eps_score, "reasons": reasons}


def calculate_portfolio_score(state: BuySignalState) -> dict:
    reasons = [*state.get("reasons", [])]
    if not state.get("portfolio_data_available", True):
        reasons.append("계좌 정보가 없어 계좌 점수에 중립값 적용 (+10)")
        return {"portfolio_score": 10, "reasons": reasons}

    score = 0
    weight_ratio = state["current_weight"] / state["target_weight"]
    if weight_ratio < 0.5:
        score += 12
        reasons.append("목표 비중 대비 현재 보유 비중이 절반 미만 (+12)")
    elif weight_ratio < 0.8:
        score += 8
        reasons.append("목표 비중 대비 현재 보유 비중이 부족함 (+8)")
    elif weight_ratio < 1.0:
        score += 4
        reasons.append("현재 보유 비중이 목표 비중에 아직 도달하지 않음 (+4)")

    cash = state["cash_ratio"]
    cash_score = 8 if cash >= 30 else 6 if cash >= 20 else 3 if cash >= 10 else 0
    if cash_score:
        score += cash_score
        reasons.append(f"현금 비중이 {cash:.1f}%로 매수 여력이 있음 (+{cash_score})")
    return {"portfolio_score": score, "reasons": reasons}


def calculate_total_score(state: BuySignalState) -> dict:
    total = sum(state[key] for key in (
        "market_score", "stock_score", "company_score", "portfolio_score"
    ))
    if total >= 80:
        decision, ratio = "적극 매수", 0.30
    elif total >= 65:
        decision, ratio = "분할 매수", 0.15
    elif total >= 50:
        decision, ratio = "관찰", 0.0
    else:
        decision, ratio = "매수 보류", 0.0
    return {"total_score": total, "base_decision": decision, "buy_ratio": ratio}


def apply_risk_guard(state: BuySignalState) -> dict:
    blocked = False
    limited = False
    risk_reasons: list[str] = []
    portfolio_available = state.get("portfolio_data_available", True)
    if portfolio_available and state["current_weight"] >= state["max_weight"]:
        blocked = True
        risk_reasons.append(
            f"현재 비중 {state['current_weight']:.1f}%가 최대 허용 비중 "
            f"{state['max_weight']:.1f}% 이상"
        )
    if portfolio_available and state["cash_ratio"] < state["minimum_cash_ratio"]:
        blocked = True
        risk_reasons.append(
            f"현금 비중 {state['cash_ratio']:.1f}%가 최소 유지 비중 "
            f"{state['minimum_cash_ratio']:.1f}% 미만"
        )
    if portfolio_available and state["portfolio_drawdown"] <= -20:
        limited = True
        risk_reasons.append(
            f"계좌 낙폭이 {state['portfolio_drawdown']:.1f}%로 추가 매수 규모 제한"
        )
    return {
        "risk_blocked": blocked,
        "risk_limited": limited,
        "risk_reasons": risk_reasons,
    }


def make_final_decision(state: BuySignalState) -> dict:
    if state["risk_blocked"]:
        return {"decision": "매수 금지", "buy_ratio": 0.0}
    if state["risk_limited"] and state["buy_ratio"] > 0:
        return {"decision": "제한적 분할 매수", "buy_ratio": min(state["buy_ratio"], 0.05)}
    return {"decision": state["base_decision"], "buy_ratio": state["buy_ratio"]}


def save_snapshot(state: BuySignalState) -> dict:
    if not state.get("persist", True):
        logger.info("[save] persist=False, DB 저장 생략")
        return {"snapshot_id": None}
    snapshot_id = save_buy_signal_snapshot(
        symbol=state["symbol"], as_of=state.get("as_of"),
        market_health_score=state["market_health_score"],
        market_opportunity_score=state["market_opportunity_score"],
        market_score=state["market_score"], stock_score=state["stock_score"],
        company_score=state["company_score"],
        portfolio_score=state["portfolio_score"], total_score=state["total_score"],
        base_decision=state["base_decision"], decision=state["decision"],
        buy_ratio=state["buy_ratio"], risk_blocked=state["risk_blocked"],
        risk_limited=state["risk_limited"], risk_reasons=state["risk_reasons"],
        score_reasons=state["reasons"], input_data=state["input_data"],
    )
    return {"snapshot_id": snapshot_id}


builder = StateGraph(BuySignalState)
nodes = (
    ("validate_input", validate_input),
    ("market_analysis", calculate_market_score),
    ("stock_analysis", calculate_stock_score),
    ("company_analysis", calculate_company_score),
    ("portfolio_analysis", calculate_portfolio_score),
    ("calculate_total", calculate_total_score),
    ("risk_guard", apply_risk_guard),
    ("final_decision", make_final_decision),
    ("save_snapshot", save_snapshot),
)
for node_name, node_function in nodes:
    builder.add_node(node_name, node_function)
builder.add_edge(START, nodes[0][0])
for (source, _), (target, _) in zip(nodes, nodes[1:]):
    builder.add_edge(source, target)
builder.add_edge(nodes[-1][0], END)

graph = builder.compile()
