import logging
from datetime import date, datetime
from typing import Any
from urllib.parse import quote

import requests

from app.config import settings


logger = logging.getLogger(__name__)


def _json_value(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(item) for item in value]
    return value


def _configuration() -> tuple[str, str]:
    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        raise RuntimeError(
            "SUPABASE_URL과 SUPABASE_SERVICE_ROLE_KEY 또는 "
            "SUPABASE_ANON_KEY가 필요합니다."
        )
    return settings.SUPABASE_URL, settings.SUPABASE_KEY


def _request(
    method: str,
    table: str,
    *,
    payload: dict[str, Any],
    params: dict[str, str] | None = None,
    prefer: str | None = None,
) -> None:
    base_url, api_key = _configuration()
    schema = settings.SUPABASE_SCHEMA
    rest_table = table.lower()
    rest_payload = {str(key).lower(): value for key, value in payload.items()}
    rest_params = (
        {str(key).lower(): value for key, value in params.items()}
        if params else None
    )
    headers = {
        "apikey": api_key,
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept-Profile": schema,
        "Content-Profile": schema,
    }
    if prefer:
        headers["Prefer"] = prefer

    response = requests.request(
        method,
        f"{base_url}/rest/v1/{quote(rest_table, safe='')}",
        headers=headers,
        params=rest_params,
        json=_json_value(rest_payload),
        timeout=settings.SUPABASE_TIMEOUT_SEC,
    )
    if not response.ok:
        detail = (response.text or "").strip()[:500]
        raise RuntimeError(
            f"Supabase {method} {table} failed "
            f"({response.status_code}): {detail}"
        )


def insert_row(table: str, row: dict[str, Any]) -> None:
    _request(
        "POST",
        table,
        payload=row,
        prefer="return=minimal",
    )
    logger.info("[SupabaseRepository] inserted table=%s", table)


def update_row(table: str, key_column: str, key: Any, values: dict[str, Any]) -> None:
    _request(
        "PATCH",
        table,
        payload=values,
        params={key_column: f"eq.{key}"},
        prefer="return=minimal",
    )
    logger.info(
        "[SupabaseRepository] updated table=%s %s=%s",
        table,
        key_column,
        key,
    )
