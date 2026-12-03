"""Buy-only portfolio snapshots; prices come from the existing Snowflake cache."""

import logging
import re
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal, localcontext


LOGGER = logging.getLogger(__name__)
SCHEMA = "DEMO_RAW_DB.RAW"
SUMMARY = f"{SCHEMA}.BOT_DAILY_SNAPSHOT"
DETAIL = f"{SCHEMA}.BOT_POSITION_DAILY_SNAPSHOT"
ZERO = Decimal("0")

DETAIL_COLUMNS = (
    "SNAPSHOT_DATE", "BOT_ID", "MARKET", "SYMBOL", "SYMBOL_NAME", "CURRENCY",
    "QUANTITY", "AVG_BUY_PRICE", "CURRENT_PRICE", "HOLDING_COST", "STOCK_VALUE",
    "UNREALIZED_PNL", "UNREALIZED_RETURN_PCT", "PRICE_UPDATED_AT", "SNAPSHOT_AT", "CAPTURED_AT",
)
SUMMARY_COLUMNS = (
    "SNAPSHOT_DATE", "BOT_ID", "CURRENCY", "CUMULATIVE_BUY_COUNT", "HOLDING_SYMBOL_COUNT",
    "HOLDING_COST", "STOCK_VALUE", "CASH_BALANCE", "TOTAL_ASSET",
    "UNREALIZED_PNL", "UNREALIZED_RETURN_PCT", "SNAPSHOT_AT", "CAPTURED_AT",
)
LEGACY_NULL_COLUMNS = {
    DETAIL: ("HOLDING_COST_KRW", "STOCK_VALUE_KRW", "UNREALIZED_PNL_KRW",
             "FX_RATE_TO_KRW", "FX_RATE_AT"),
    SUMMARY: ("HOLDING_COST_KRW", "STOCK_VALUE_KRW", "CASH_BALANCE_KRW",
              "TOTAL_ASSET_KRW", "UNREALIZED_PNL_KRW"),
}


def _positive(value, field):
    if value is None:
        raise ValueError(f"{field} is missing")
    number = Decimal(str(value))
    if not number.is_finite() or number <= ZERO:
        raise ValueError(f"{field} must be a finite positive number: {value}")
    return number


def _metadata(symbol, metadata):
    # Do not guess the currency of overseas symbols from their spelling.
    domestic = re.fullmatch(r"[0-9]{6}(?:\.(?:KS|KQ))?", symbol)
    market, currency = ("KR", "KRW") if domestic else (None, None)
    if symbol in metadata:
        item = metadata[symbol]
        if not isinstance(item, dict):
            LOGGER.warning("Invalid market/currency metadata: symbol=%s; keeping defaults", symbol)
            return market, currency
        invalid_fields = []
        market_override = item.get("market")
        if isinstance(market_override, str):
            market_override = market_override.strip().upper()
        if isinstance(market_override, str) and 0 < len(market_override) <= 30:
            market = market_override
        else:
            invalid_fields.append("market")
        currency_override = item.get("currency")
        if isinstance(currency_override, str):
            currency_override = currency_override.strip().upper()
        if isinstance(currency_override, str) and re.fullmatch(r"[A-Z]{3}", currency_override):
            currency = currency_override
        else:
            invalid_fields.append("currency")
        if invalid_fields:
            LOGGER.warning(
                "Missing/invalid metadata fields: symbol=%s fields=%s; keeping field defaults",
                symbol, ",".join(invalid_fields),
            )
    elif not domestic:
        LOGGER.info("Missing market/currency metadata: symbol=%s; storing NULL metadata", symbol)
    return market, currency


def build_snapshot(rows, snapshot_at, captured_at, metadata, price_max_age_hours=72):
    """Aggregate each single-currency bot in its purchase/price currency.

    Each row: trade_id, bot_id, symbol, name, buy_price, buy_qty,
    current_price, price_updated_at (timezone-aware).
    """
    if price_max_age_hours <= 0:
        raise ValueError("price_max_age_hours must be positive")
    snapshot_date = snapshot_at.date()
    groups = defaultdict(list)
    seen = set()
    counts = defaultdict(int)
    for row in rows:
        trade_id, bot_id, symbol, *_ = row
        if bot_id is None or not symbol or not symbol.strip():
            raise ValueError("Purchase has no bot_id or symbol")
        if trade_id is not None:
            key = (bot_id, trade_id)
            if key in seen:
                raise ValueError(f"Duplicate purchase identity: {key}")
            seen.add(key)
        groups[(bot_id, symbol.strip().upper())].append(row)
        counts[bot_id] += 1

    details = []
    # Keep enough precision for multiplication and weighted averages.
    with localcontext() as context:
        context.prec = 60
        for (bot_id, symbol), purchases in sorted(groups.items()):
            market, currency = _metadata(symbol, metadata)
            quantity = ZERO
            cost = ZERO
            for row in purchases:
                buy_price = _positive(row[4], f"{bot_id}/{symbol} BUY_PRICE")
                buy_qty = _positive(row[5], f"{bot_id}/{symbol} BUY_QTY")
                quantity += buy_qty
                cost += buy_price * buy_qty

            price, price_at = purchases[0][6:8]
            if price is not None:
                price = _positive(price, f"{symbol} CURRENT_PRICE")
            if (
                price_at is None
                or price_at > captured_at
                or captured_at - price_at > timedelta(hours=price_max_age_hours)
            ):
                price = None
            if price is None:
                LOGGER.warning("Missing/stale valuation price: bot=%s symbol=%s", bot_id, symbol)

            # Amounts stay in the source currency even when its label is unknown.
            value = quantity * price if price is not None else None
            pnl = value - cost if value is not None else None
            details.append(dict(zip(DETAIL_COLUMNS, (
                snapshot_date, bot_id, market, symbol,
                next((r[3] for r in purchases if r[3]), None), currency,
                quantity, cost / quantity, price, cost, value, pnl,
                pnl / cost * 100 if pnl is not None else None,
                price_at, snapshot_at, captured_at,
            ))))

        by_bot = defaultdict(list)
        for detail in details:
            by_bot[detail["BOT_ID"]].append(detail)
        summaries = []
        for bot_id, positions in sorted(by_bot.items()):
            currencies = {position["CURRENCY"] for position in positions}
            known_currencies = currencies - {None}
            if len(known_currencies) > 1:
                raise ValueError(
                    f"Mixed currencies for bot {bot_id}: {', '.join(sorted(known_currencies))}"
                )
            currency = next(iter(known_currencies)) if None not in currencies else None

            def complete_sum(column):
                values = [position[column] for position in positions]
                return sum(values, ZERO) if all(v is not None for v in values) else None

            cost = complete_sum("HOLDING_COST")
            value = complete_sum("STOCK_VALUE")
            pnl = value - cost if value is not None and cost is not None else None
            summaries.append(dict(zip(SUMMARY_COLUMNS, (
                snapshot_date, bot_id, currency, counts[bot_id], len(positions), cost, value,
                None, None, pnl, pnl / cost * 100 if pnl is not None else None,
                snapshot_at, captured_at,
            ))))
    return details, summaries


def _insert(cursor, table, columns, rows):
    if rows:
        # Override legacy defaults explicitly so native amounts cannot appear as KRW.
        legacy_columns = LEGACY_NULL_COLUMNS.get(table, ())
        insert_columns = (*columns, *legacy_columns)
        cursor.executemany(
            f"INSERT INTO {table} ({', '.join(insert_columns)}) "
            f"VALUES ({', '.join(['%s'] * len(insert_columns))})",
            [tuple(row[column] for column in columns) + (None,) * len(legacy_columns) for row in rows],
        )


def save_snapshot(connection, snapshot_at, captured_at, metadata,
                  buy_timezone="Asia/Seoul", price_max_age_hours=72):
    """Read once, calculate once, and commit both tables in one transaction.

    The DAG serializes runs. Existing dates are immutable; reruns are no-ops.
    Existing tables must be provisioned separately (no DDL inside this transaction).
    """
    cursor = connection.cursor()
    try:
        connection.autocommit(False)
        counts = []
        for table in (SUMMARY, DETAIL):
            cursor.execute(
                f"SELECT COUNT(*) FROM {table} WHERE SNAPSHOT_DATE = %s",
                (snapshot_at.date(),),
            )
            counts.append(cursor.fetchone()[0])
        if any(counts):
            if not all(counts):
                raise ValueError("Incomplete existing snapshot; inspect both tables before retrying")
            connection.rollback()
            return {"status": "already_exists", "bots": counts[0], "positions": counts[1]}

        # UPDATE_DT is KST TIMESTAMP_NTZ in update_bot_trade_current_info.py.
        # Deduplicate the price cache so a bad duplicate cannot multiply quantities.
        cursor.execute(
            f"""
            SELECT T.TRADE_ID, T.BOT_ID, UPPER(TRIM(T.SYMBOL)),
                   COALESCE(T.SYMBOL_NAME, P.SYMBOL_NAME),
                   T.BUY_PRICE, T.BUY_QTY, P.CURRENT_PRICE,
                   P.UPDATE_DT
            FROM {SCHEMA}.BOT_TRADE_SENARIO T
            LEFT JOIN (
                SELECT SYMBOL, SYMBOL_NAME, CURRENT_PRICE, UPDATE_DT
                FROM {SCHEMA}.BOT_TRADE_CURRENT_INFO
                WHERE UPDATE_DT <= %s::TIMESTAMP_NTZ
                QUALIFY ROW_NUMBER() OVER (
                    PARTITION BY UPPER(TRIM(SYMBOL))
                    ORDER BY UPDATE_DT DESC, CURRENT_PRICE DESC, SYMBOL_NAME DESC
                ) = 1
            ) P ON UPPER(TRIM(T.SYMBOL)) = UPPER(TRIM(P.SYMBOL))
            WHERE CONVERT_TIMEZONE(%s, 'Asia/Seoul', T.BUY_AT)
                  <= %s::TIMESTAMP_NTZ
            """,
            (captured_at.replace(tzinfo=None), buy_timezone,
             snapshot_at.replace(tzinfo=None)),
        )
        rows = []
        for source in cursor.fetchall():
            row = list(source)
            if row[7] is not None:
                row[7] = row[7].replace(tzinfo=captured_at.tzinfo)
            rows.append(row)
        if not rows:
            connection.rollback()
            return {"status": "no_purchases", "bots": 0, "positions": 0}

        details, summaries = build_snapshot(
            rows, snapshot_at, captured_at, metadata, price_max_age_hours,
        )
        _insert(cursor, DETAIL, DETAIL_COLUMNS, details)
        _insert(cursor, SUMMARY, SUMMARY_COLUMNS, summaries)
        connection.commit()
        return {"status": "saved", "bots": len(summaries), "positions": len(details)}
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
