import argparse
import json
import logging
from pathlib import Path
from typing import Any

from app.config import settings  # noqa: F401  Load environment variables
from app.graphs.buy_signal import graph
from app.repositories.buy_signal_repository import ensure_buy_signal_table
from app.stocks.yfinance_buy_signal import build_buy_signal_payload


logger = logging.getLogger(__name__)


def execute_buy_signal_logic(
    payload: dict[str, Any],
    *,
    persist: bool = True,
) -> dict:
    """Calculate a buy signal and, by default, save it to Snowflake."""
    graph_input = dict(payload)
    graph_input["persist"] = persist
    logger.info(
        "[BuySignalService] start symbol=%s persist=%s",
        graph_input.get("symbol"), persist,
    )
    result = graph.invoke(graph_input)
    logger.info(
        "[BuySignalService] completed symbol=%s score=%s decision=%s snapshot_id=%s",
        result["symbol"], result["total_score"], result["decision"],
        result.get("snapshot_id"),
    )
    return result


def execute_buy_signal_for_symbol(
    symbol: str,
    *,
    persist: bool = True,
    current_weight: float | None = None,
    target_weight: float | None = None,
    cash_ratio: float | None = None,
    max_weight: float = 15.0,
    minimum_cash_ratio: float = 10.0,
    portfolio_drawdown: float = 0.0,
) -> dict:
    payload = build_buy_signal_payload(
        symbol,
        current_weight=current_weight,
        target_weight=target_weight,
        cash_ratio=cash_ratio,
        max_weight=max_weight,
        minimum_cash_ratio=minimum_cash_ratio,
        portfolio_drawdown=portfolio_drawdown,
    )
    return execute_buy_signal_logic(payload, persist=persist)


def _load_payload(input_path: str | None, inline_json: str | None) -> dict:
    if input_path:
        with Path(input_path).open("r", encoding="utf-8") as input_file:
            value = json.load(input_file)
    else:
        value = json.loads(inline_json or "{}")
    if not isinstance(value, dict):
        raise ValueError("input JSON must be an object")
    return value


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="LangGraph 매수 점수를 계산하고 Snowflake에 스냅샷을 저장합니다."
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--symbol", help="yfinance로 분석할 종목 심볼 (예: NVDA)")
    source.add_argument("--input", help="입력 JSON 파일 경로")
    source.add_argument("--json", help="인라인 JSON 객체")
    parser.add_argument("--current-weight", type=float, help="현재 종목 비중(%%)")
    parser.add_argument("--target-weight", type=float, help="목표 종목 비중(%%)")
    parser.add_argument("--cash-ratio", type=float, help="현재 현금 비중(%%)")
    parser.add_argument("--max-weight", type=float, default=15.0, help="최대 종목 비중(%%)")
    parser.add_argument(
        "--minimum-cash-ratio", type=float, default=10.0,
        help="최소 유지 현금 비중(%%)",
    )
    parser.add_argument(
        "--portfolio-drawdown", type=float, default=0.0,
        help="현재 계좌 낙폭(%%, 예: -12.5)",
    )
    parser.add_argument(
        "--no-save", action="store_true",
        help="점수만 계산하고 DB에는 저장하지 않습니다.",
    )
    parser.add_argument(
        "--init-db", action="store_true",
        help="BUY_SIGNAL_SNAPSHOTS 테이블만 생성하고 종료합니다.",
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    if args.init_db:
        ensure_buy_signal_table()
        print("BUY_SIGNAL_SNAPSHOTS table is ready.")
        return
    if not args.symbol and not args.input and not args.json:
        parser.error("--symbol, --input or --json is required (except with --init-db)")

    account_values = (args.current_weight, args.target_weight, args.cash_ratio)
    supplied_account_values = sum(value is not None for value in account_values)
    if supplied_account_values not in (0, 3):
        parser.error(
            "--current-weight, --target-weight, --cash-ratio는 함께 지정해야 합니다."
        )
    if not args.symbol and supplied_account_values:
        parser.error("계좌 CLI 옵션은 --symbol과 함께 사용해야 합니다.")

    if args.symbol:
        result = execute_buy_signal_for_symbol(
            args.symbol,
            persist=not args.no_save,
            current_weight=args.current_weight,
            target_weight=args.target_weight,
            cash_ratio=args.cash_ratio,
            max_weight=args.max_weight,
            minimum_cash_ratio=args.minimum_cash_ratio,
            portfolio_drawdown=args.portfolio_drawdown,
        )
    else:
        payload = _load_payload(args.input, args.json)
        result = execute_buy_signal_logic(payload, persist=not args.no_save)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    main()
