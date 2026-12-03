"""Ask OpenAI for the market brief and news, then store them in Snowflake.

The API key and model come from the process environment (``.env`` via
docker-compose ``env_file``):

* ``OPENAI_API_KEY``
* ``OPENAI_MODEL`` (optional, default ``gpt-4.1``)

Rows are written with ``snowflake_conn136`` into ``MARKET_REPORTS`` in that
connection's database and schema. ``SYMBOLS`` is ``MARKET``. The market-flow
text and the news text are stored in matching columns when the table has
them, otherwise both are written into one body column.
"""

from __future__ import annotations

import logging
import os
import uuid
from datetime import date
from typing import Any

import pendulum
import requests
from airflow.decorators import dag, task
from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook


LOGGER = logging.getLogger(__name__)
SNOWFLAKE_CONN_ID = "snowflake_conn136"
TABLE_NAME = "MARKET_REPORTS"
RESPONSES_URL = "https://api.openai.com/v1/responses"
DEFAULT_MODEL = "gpt-4.1"

MARKET_BRIEF_QUESTION = """주식 분석을 위해 현재 기준 시장 흐름이 전체적으로 어떤지 알려줘.

미국과 한국 주식을 함께 봐 줘. 지수, 금리, 환율, 유가, 투자 심리처럼 시장 전체를 가늠하는 항목만 다루고, 개별 종목 추천은 하지 마.
오늘 날짜를 기준으로 최근 흐름을 요약하고, 근거가 된 출처를 함께 적어 줘.
확인되지 않은 숫자는 만들지 마."""

MARKET_NEWS_QUESTION = """주식 분석을 위해 현재 기준 시장 흐름과 주요 뉴스를 알려줘.

1. 주요 뉴스
오늘과 최근 거래일에 시장을 움직였거나 움직일 수 있는 뉴스만 골라 줘. 미국과 한국을 나누고, 각 뉴스마다 무슨 일이 있었는지와 시장에 어떤 의미인지 한두 문장으로 적어 줘.

오늘 날짜를 기준으로 쓰고, 근거가 된 출처를 함께 적어 줘.
확인되지 않은 숫자는 만들지 마."""

BRIEF_COLUMNS = ("MARKET_BRIEF", "BRIEF", "MARKET_FLOW")
NEWS_COLUMNS = ("MARKET_NEWS", "NEWS", "NEWS_CONTENT")
BODY_COLUMNS = ("CONTENT", "REPORT_CONTENT", "REPORT", "BODY", "TEXT", "SUMMARY")
DATE_COLUMNS = ("REPORT_DATE", "BASE_DATE", "AS_OF_DATE", "TRADE_DATE")
TIMESTAMP_COLUMNS = ("CREATED_AT", "LOADED_AT", "UPDATED_AT", "CREATED_DT", "UPDATE_DT")


def _question(body: str) -> str:
    return f"오늘 날짜는 {date.today().isoformat()}이다.\n\n{body}"


def _response_text(payload: dict[str, Any]) -> str:
    parts = []
    for item in payload.get("output") or []:
        if item.get("type") != "message":
            continue
        for content in item.get("content") or []:
            if content.get("type") == "output_text" and content.get("text"):
                parts.append(content["text"])
    if not parts:
        raise RuntimeError(f"응답에서 텍스트를 찾지 못했습니다: {payload}")
    return "\n".join(parts)


def _ask(api_key: str, model: str, question: str) -> str:
    response = requests.post(
        RESPONSES_URL,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "tools": [{"type": "web_search"}],
            "input": question,
        },
        timeout=180,
    )
    if not response.ok:
        raise RuntimeError(f"OpenAI API 오류 ({response.status_code}): {response.text}")
    return _response_text(response.json())


def _table_columns(cursor: Any) -> list[dict[str, Any]]:
    cursor.execute(f"DESCRIBE TABLE {TABLE_NAME}")
    columns = []
    for row in cursor.fetchall():
        name, data_type, kind, nullable = row[:4]
        default = row[4] if len(row) > 4 else None
        if str(kind).upper() != "COLUMN":
            continue
        default_text = "" if default is None else str(default).strip()
        columns.append(
            {
                "name": str(name).upper(),
                "type": str(data_type).upper(),
                "nullable": str(nullable).upper() == "Y",
                "default": default_text,
            }
        )
    if not columns:
        raise RuntimeError(f"{TABLE_NAME} 컬럼을 찾지 못했습니다.")
    return columns


def _next_id(cursor: Any, data_type: str) -> Any:
    if any(token in data_type for token in ("CHAR", "STRING", "TEXT", "VARCHAR")):
        return str(uuid.uuid4())
    cursor.execute(f'SELECT COALESCE(MAX("ID"), 0) + 1 FROM {TABLE_NAME}')
    return cursor.fetchone()[0]


def _first_present(columns: set[str], candidates: tuple[str, ...]) -> str | None:
    for name in candidates:
        if name in columns:
            return name
    return None


def _row(columns: list[dict[str, Any]], brief: str, news: str, model: str) -> dict[str, Any]:
    available = {column["name"] for column in columns}
    symbol_column = "SYMBOLS" if "SYMBOLS" in available else "SYMBOL" if "SYMBOL" in available else None
    if symbol_column is None:
        raise RuntimeError(f"{TABLE_NAME}에 SYMBOLS 컬럼이 없습니다: {columns}")

    brief_column = _first_present(available, BRIEF_COLUMNS)
    news_column = _first_present(available, NEWS_COLUMNS)
    body_column = _first_present(available, BODY_COLUMNS)
    combined = f"## 시장 흐름\n{brief}\n\n## 주요 뉴스\n{news}"

    values: dict[str, Any] = {symbol_column: "MARKET"}
    if brief_column and news_column:
        values[brief_column] = brief
        values[news_column] = news
    elif body_column:
        values[body_column] = combined
    elif brief_column:
        values[brief_column] = combined
    elif news_column:
        values[news_column] = combined
    else:
        raise RuntimeError(
            f"{TABLE_NAME}에 시장 흐름이나 뉴스를 넣을 본문 컬럼이 없습니다: {columns}"
        )

    now = pendulum.now("Asia/Seoul")
    date_column = _first_present(available, DATE_COLUMNS)
    if date_column:
        values[date_column] = now.date().isoformat()
    for name in TIMESTAMP_COLUMNS:
        if name in available and name not in values:
            values[name] = now.naive().isoformat(sep=" ")
    if "MODEL" in available:
        values["MODEL"] = model
    if "SOURCE" in available:
        values["SOURCE"] = "openai"
    return values


def _insert(cursor: Any, values: dict[str, Any]) -> None:
    columns = list(values)
    quoted = ", ".join(f'"{name}"' for name in columns)
    placeholders = ", ".join(["%s"] * len(columns))
    cursor.execute(
        f"INSERT INTO {TABLE_NAME} ({quoted}) VALUES ({placeholders})",
        tuple(values[name] for name in columns),
    )


@dag(
    dag_id="report_dag",
    start_date=pendulum.datetime(2026, 8, 1, tz="Asia/Seoul"),
    schedule="0 8,17,20 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["report", "openai", "snowflake"],
)
def report_dag():
    @task(retries=1)
    def load_market_report() -> dict[str, Any]:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY가 없습니다. .env에 키를 넣으세요.")
        model = os.getenv("OPENAI_MODEL") or DEFAULT_MODEL

        brief = _ask(api_key, model, _question(MARKET_BRIEF_QUESTION))
        news = _ask(api_key, model, _question(MARKET_NEWS_QUESTION))
        LOGGER.info("OpenAI market brief and news collected with model %s", model)

        hook = SnowflakeHook(snowflake_conn_id=SNOWFLAKE_CONN_ID)
        connection = hook.get_conn()
        try:
            with connection.cursor() as cursor:
                columns = _table_columns(cursor)
                values = _row(columns, brief, news, model)
                id_column = next((column for column in columns if column["name"] == "ID"), None)
                if (
                    id_column
                    and "ID" not in values
                    and not id_column["nullable"]
                    and not id_column["default"]
                ):
                    values["ID"] = _next_id(cursor, id_column["type"])
                _insert(cursor, values)
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

        LOGGER.info("Inserted MARKET report into %s columns %s", TABLE_NAME, sorted(values))
        return {"table": TABLE_NAME, "symbols": "MARKET", "columns": sorted(values)}

    load_market_report()


report_dag()
