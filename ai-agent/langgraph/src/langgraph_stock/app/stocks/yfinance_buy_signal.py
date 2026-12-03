import logging
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd
import yfinance as yf


logger = logging.getLogger(__name__)
KST = ZoneInfo("Asia/Seoul")
MARKET_TICKERS = ("^GSPC", "^IXIC", "^VIX", "^TNX")


def _close_series(frame: pd.DataFrame, ticker: str) -> pd.Series:
    if frame.empty:
        raise ValueError("yfinance returned no price data")

    if isinstance(frame.columns, pd.MultiIndex):
        level_zero = set(frame.columns.get_level_values(0))
        if ticker in level_zero:
            values = frame[ticker]["Close"]
        elif "Close" in level_zero:
            values = frame["Close"][ticker]
        else:
            raise ValueError(f"{ticker}: Close column not found")
    else:
        if "Close" not in frame.columns:
            raise ValueError(f"{ticker}: Close column not found")
        values = frame["Close"]

    series = pd.to_numeric(values, errors="coerce").dropna()
    if series.empty:
        raise ValueError(f"{ticker}: no usable closing prices")
    return series


def _require_rows(series: pd.Series, count: int, ticker: str) -> None:
    if len(series) < count:
        raise ValueError(
            f"{ticker}: at least {count} trading days are required; got {len(series)}"
        )


def _growth_percent(value: Any) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number * 100 if abs(number) <= 5 else number


def _load_growth(symbol: str, warnings: list[str]) -> tuple[float, float]:
    try:
        info = yf.Ticker(symbol).get_info() or {}
    except Exception as exc:
        logger.warning("[yfinance] %s fundamentals unavailable: %s", symbol, exc)
        warnings.append(f"기업 성장률 조회 실패: {exc}")
        return 0.0, 0.0

    revenue_growth = _growth_percent(info.get("revenueGrowth"))
    eps_growth = _growth_percent(info.get("earningsGrowth"))
    if revenue_growth is None:
        warnings.append("매출 성장률이 없어 0%로 계산")
        revenue_growth = 0.0
    if eps_growth is None:
        warnings.append("EPS 성장률이 없어 0%로 계산")
        eps_growth = 0.0
    return revenue_growth, eps_growth


def _load_sp500_ath(sp500: pd.Series, warnings: list[str]) -> float:
    try:
        history = yf.Ticker("^GSPC").history(period="max", auto_adjust=True)
        closes = pd.to_numeric(history["Close"], errors="coerce").dropna()
        if not closes.empty:
            return float(closes.max())
    except Exception as exc:
        logger.warning("[yfinance] S&P500 ATH lookup failed: %s", exc)
        warnings.append("S&P500 전체 ATH 조회 실패로 최근 2년 고점 사용")
    if "S&P500 전체 ATH 조회 실패로 최근 2년 고점 사용" not in warnings:
        warnings.append("S&P500 전체 ATH 조회 실패로 최근 2년 고점 사용")
    return float(sp500.max())


def build_buy_signal_payload(
    symbol: str,
    *,
    current_weight: float | None = None,
    target_weight: float | None = None,
    cash_ratio: float | None = None,
    max_weight: float = 15.0,
    minimum_cash_ratio: float = 10.0,
    portfolio_drawdown: float = 0.0,
) -> dict[str, Any]:
    symbol = str(symbol or "").strip().upper()
    if not symbol:
        raise ValueError("symbol is required")

    portfolio_values = (current_weight, target_weight, cash_ratio)
    supplied_count = sum(value is not None for value in portfolio_values)
    if supplied_count not in (0, 3):
        raise ValueError(
            "current_weight, target_weight and cash_ratio must be supplied together"
        )
    portfolio_available = supplied_count == 3

    tickers = list(dict.fromkeys((*MARKET_TICKERS, symbol)))
    logger.info("[yfinance] downloading %s", ", ".join(tickers))
    prices = yf.download(
        tickers=tickers,
        period="2y",
        interval="1d",
        auto_adjust=True,
        progress=False,
        group_by="ticker",
        threads=True,
    )

    sp500 = _close_series(prices, "^GSPC")
    nasdaq = _close_series(prices, "^IXIC")
    vix = _close_series(prices, "^VIX")
    us10y = _close_series(prices, "^TNX")
    stock = _close_series(prices, symbol)
    for ticker, series, rows in (
        ("^GSPC", sp500, 200),
        ("^IXIC", nasdaq, 200),
        ("^TNX", us10y, 20),
        (symbol, stock, 252),
    ):
        _require_rows(series, rows, ticker)

    warnings: list[str] = []
    revenue_growth, eps_growth = _load_growth(symbol, warnings)
    payload: dict[str, Any] = {
        "symbol": symbol,
        "sp500_price": float(sp500.iloc[-1]),
        "sp500_ma200": float(sp500.tail(200).mean()),
        "nasdaq_price": float(nasdaq.iloc[-1]),
        "nasdaq_ma200": float(nasdaq.tail(200).mean()),
        "vix": float(vix.iloc[-1]),
        "us10y": float(us10y.iloc[-1]),
        "us10y_20d_avg": float(us10y.tail(20).mean()),
        "sp500_ath": _load_sp500_ath(sp500, warnings),
        "stock_price": float(stock.iloc[-1]),
        "stock_52w_high": float(stock.tail(252).max()),
        "stock_ma200": float(stock.tail(200).mean()),
        "stock_ma50": float(stock.tail(50).mean()),
        "stock_20d_return": float((stock.iloc[-1] / stock.iloc[-21] - 1) * 100),
        "revenue_growth": revenue_growth,
        "eps_growth": eps_growth,
        "current_weight": float(current_weight if current_weight is not None else 0.0),
        "target_weight": float(target_weight if target_weight is not None else 10.0),
        "cash_ratio": float(cash_ratio if cash_ratio is not None else 0.0),
        "max_weight": float(max_weight),
        "minimum_cash_ratio": float(minimum_cash_ratio),
        "portfolio_drawdown": float(portfolio_drawdown),
        "portfolio_data_available": portfolio_available,
        "data_source": "yfinance",
        "data_warnings": warnings,
        "as_of": datetime.now(KST).isoformat(),
    }
    return payload
