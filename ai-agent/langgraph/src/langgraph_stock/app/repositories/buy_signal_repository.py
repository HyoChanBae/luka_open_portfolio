import json
import logging
from datetime import datetime
from uuid import uuid4

from app.repositories.report_repository import _connect, kst_now_naive


logger = logging.getLogger(__name__)

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS BUY_SIGNAL_SNAPSHOTS (
    SIGNAL_ID VARCHAR(36) NOT NULL,
    SYMBOL VARCHAR(20) NOT NULL,
    AS_OF TIMESTAMP_NTZ NOT NULL,
    MARKET_HEALTH_SCORE NUMBER(3, 0) NOT NULL,
    MARKET_OPPORTUNITY_SCORE NUMBER(3, 0) NOT NULL,
    MARKET_SCORE NUMBER(3, 0) NOT NULL,
    STOCK_SCORE NUMBER(3, 0) NOT NULL,
    COMPANY_SCORE NUMBER(3, 0) NOT NULL,
    PORTFOLIO_SCORE NUMBER(3, 0) NOT NULL,
    TOTAL_SCORE NUMBER(3, 0) NOT NULL,
    BASE_DECISION VARCHAR(30) NOT NULL,
    DECISION VARCHAR(30) NOT NULL,
    BUY_RATIO FLOAT NOT NULL,
    RISK_BLOCKED BOOLEAN NOT NULL,
    RISK_LIMITED BOOLEAN NOT NULL,
    RISK_REASONS VARCHAR(16777216),
    SCORE_REASONS VARCHAR(16777216),
    INPUT_DATA VARCHAR(16777216) NOT NULL,
    CREATED_AT TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    PRIMARY KEY (SIGNAL_ID)
)
"""


def ensure_buy_signal_table() -> None:
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(CREATE_TABLE_SQL)
        conn.commit()
    finally:
        conn.close()


def save_buy_signal_snapshot(
    *,
    symbol: str,
    as_of: datetime | None,
    market_health_score: int,
    market_opportunity_score: int,
    market_score: int,
    stock_score: int,
    company_score: int,
    portfolio_score: int,
    total_score: int,
    base_decision: str,
    decision: str,
    buy_ratio: float,
    risk_blocked: bool,
    risk_limited: bool,
    risk_reasons: list[str],
    score_reasons: list[str],
    input_data: dict,
) -> str:
    signal_id = str(uuid4())
    observed_at = as_of or kst_now_naive()
    values = (
        signal_id, symbol, observed_at,
        market_health_score, market_opportunity_score, market_score,
        stock_score, company_score, portfolio_score, total_score,
        base_decision, decision, buy_ratio, risk_blocked, risk_limited,
        json.dumps(risk_reasons, ensure_ascii=False, default=str),
        json.dumps(score_reasons, ensure_ascii=False, default=str),
        json.dumps(input_data, ensure_ascii=False, default=str),
    )

    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(CREATE_TABLE_SQL)
        cur.execute(
            """
            INSERT INTO BUY_SIGNAL_SNAPSHOTS (
                SIGNAL_ID, SYMBOL, AS_OF,
                MARKET_HEALTH_SCORE, MARKET_OPPORTUNITY_SCORE, MARKET_SCORE,
                STOCK_SCORE, COMPANY_SCORE, PORTFOLIO_SCORE, TOTAL_SCORE,
                BASE_DECISION, DECISION, BUY_RATIO,
                RISK_BLOCKED, RISK_LIMITED, RISK_REASONS,
                SCORE_REASONS, INPUT_DATA
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s, %s
            )
            """,
            values,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    logger.info(
        "[BuySignalRepository] saved id=%s symbol=%s score=%s decision=%s",
        signal_id, symbol, total_score, decision,
    )
    return signal_id
