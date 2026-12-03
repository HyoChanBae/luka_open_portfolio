"""Migrate a table between two Snowflake Airflow connections.

Set the ``snowflake_to_snowflake2_tables`` Airflow Variable to a JSON array::

    [
      {
        "source": "SOURCE_TABLE",
        "target": "TARGET_TABLE",
        "write_mode": "replace",
        "batch_size": 5000
      }
    ]

One-, two-, and three-part table names are accepted. Unqualified source names
use the database/schema on ``snowflake_conn4`` and unqualified target names use
the database/schema on ``snowflake_conn5``. A manual DAG run's ``conf.tables``
value takes precedence over the Airflow Variable.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any

import pendulum
from airflow.decorators import dag, task
from airflow.models import Variable
from airflow.operators.python import get_current_context
from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook


LOGGER = logging.getLogger(__name__)
SOURCE_CONN_ID = "snowflake_conn6"
TARGET_CONN_ID = "snowflake_conn136"
CONFIG_VARIABLE = "snowflake_to_snowflake2_tables"
IDENTIFIER_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]*$")
TYPE_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_ ]*(?:\([^;]*\))?$")
VALID_WRITE_MODES = {"replace", "truncate", "append"}


@dataclass(frozen=True)
class TableConfig:
    source: str
    target: str
    write_mode: str
    batch_size: int


def _quoted_table_name(value: Any, field_name: str) -> str:
    """Validate and quote a one-, two-, or three-part Snowflake table name."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} is required")

    parts = value.strip().split(".")
    if not 1 <= len(parts) <= 3:
        raise ValueError(
            f"{field_name} must be TABLE, SCHEMA.TABLE, or DATABASE.SCHEMA.TABLE"
        )

    for part in parts:
        if not IDENTIFIER_PATTERN.fullmatch(part):
            raise ValueError(
                f"Invalid {field_name}: {value!r}. Only letters, numbers, '_', "
                "and '$' are allowed, and a name cannot start with a number."
            )

    # Snowflake stores ordinary, unquoted identifiers in uppercase.
    return ".".join(f'"{part.upper()}"' for part in parts)


def _quote_identifier(value: str) -> str:
    """Quote a trusted identifier returned by Snowflake metadata."""
    return f'"{value.replace(chr(34), chr(34) * 2)}"'


def _parse_table_config(raw: Any) -> TableConfig:
    if not isinstance(raw, dict):
        raise ValueError(f"Each table configuration must be an object: {raw!r}")

    source = _quoted_table_name(raw.get("source"), "source")
    target = _quoted_table_name(raw.get("target"), "target")
    write_mode = str(raw.get("write_mode", "replace")).lower()
    if write_mode not in VALID_WRITE_MODES:
        raise ValueError(
            f"write_mode must be one of {sorted(VALID_WRITE_MODES)}: {write_mode!r}"
        )

    batch_size = raw.get("batch_size", 5000)
    if isinstance(batch_size, bool) or not isinstance(batch_size, int):
        raise ValueError("batch_size must be an integer")
    if not 1 <= batch_size <= 100_000:
        raise ValueError("batch_size must be between 1 and 100000")

    return TableConfig(
        source=source,
        target=target,
        write_mode=write_mode,
        batch_size=batch_size,
    )


def _load_configuration() -> list[TableConfig]:
    context = get_current_context()
    dag_run = context.get("dag_run")
    run_conf = dag_run.conf if dag_run else {}
    raw_tables = run_conf.get("tables") if isinstance(run_conf, dict) else None

    if raw_tables is None:
        raw_tables = Variable.get(
            CONFIG_VARIABLE,
            default_var=None,
            deserialize_json=True,
        )

    if not isinstance(raw_tables, list) or not raw_tables:
        raise ValueError(
            f"Set Airflow Variable {CONFIG_VARIABLE!r} to a non-empty JSON array, "
            "or provide a non-empty conf.tables array when triggering the DAG"
        )
    return [_parse_table_config(item) for item in raw_tables]


def _read_source_columns(cursor: Any, source_table: str) -> list[tuple[str, str, bool]]:
    cursor.execute(f"DESCRIBE TABLE {source_table}")
    columns: list[tuple[str, str, bool]] = []

    for row in cursor.fetchall():
        name, data_type, kind, nullable = row[:4]
        if str(kind).upper() != "COLUMN":
            continue
        if not TYPE_PATTERN.fullmatch(str(data_type)):
            raise ValueError(f"Unsupported Snowflake column type: {data_type!r}")
        columns.append((str(name), str(data_type), str(nullable).upper() == "Y"))

    if not columns:
        raise ValueError(f"No columns found in source table {source_table}")
    return columns


@dag(
    dag_id="snowflake_to_snowflake2",
    start_date=pendulum.datetime(2026, 1, 1, tz="Asia/Seoul"),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    tags=["migration", "snowflake"],
)
def snowflake_to_snowflake2():
    @task(retries=0)
    def migrate_tables() -> list[dict[str, Any]]:
        table_configs = _load_configuration()
        source_hook = SnowflakeHook(snowflake_conn_id=SOURCE_CONN_ID)
        target_hook = SnowflakeHook(snowflake_conn_id=TARGET_CONN_ID)
        source_connection = source_hook.get_conn()
        target_connection = target_hook.get_conn()
        target_connection.autocommit(False)
        results: list[dict[str, Any]] = []

        try:
            with source_connection.cursor() as source_cursor:
                with target_connection.cursor() as target_cursor:
                    for config in table_configs:
                        LOGGER.info(
                            "Migrating %s (%s) to %s (%s), mode=%s",
                            config.source,
                            SOURCE_CONN_ID,
                            config.target,
                            TARGET_CONN_ID,
                            config.write_mode,
                        )
                        columns = _read_source_columns(source_cursor, config.source)
                        column_definitions = ", ".join(
                            f"{_quote_identifier(name)} {data_type}"
                            f"{' NOT NULL' if not nullable else ''}"
                            for name, data_type, nullable in columns
                        )

                        create_keyword = (
                            "CREATE OR REPLACE TABLE"
                            if config.write_mode == "replace"
                            else "CREATE TABLE IF NOT EXISTS"
                        )
                        target_cursor.execute(
                            f"{create_keyword} {config.target} ({column_definitions})"
                        )
                        if config.write_mode == "truncate":
                            target_cursor.execute(f"TRUNCATE TABLE {config.target}")

                        target_cursor.execute(f"SELECT COUNT(*) FROM {config.target}")
                        initial_target_count = target_cursor.fetchone()[0]

                        quoted_columns = ", ".join(
                            _quote_identifier(name) for name, _, _ in columns
                        )
                        placeholders = ", ".join(["%s"] * len(columns))
                        insert_sql = (
                            f"INSERT INTO {config.target} ({quoted_columns}) "
                            f"VALUES ({placeholders})"
                        )

                        source_cursor.execute(
                            f"SELECT {quoted_columns} FROM {config.source}"
                        )
                        migrated_count = 0
                        while True:
                            rows = source_cursor.fetchmany(config.batch_size)
                            if not rows:
                                break
                            target_cursor.executemany(insert_sql, rows)
                            migrated_count += len(rows)
                            LOGGER.info(
                                "%s -> %s: migrated %s rows",
                                config.source,
                                config.target,
                                migrated_count,
                            )

                        target_cursor.execute(f"SELECT COUNT(*) FROM {config.target}")
                        target_count = target_cursor.fetchone()[0]
                        expected_count = initial_target_count + migrated_count
                        if target_count != expected_count:
                            raise RuntimeError(
                                f"Row-count validation failed for {config.target}: "
                                f"expected={expected_count}, target={target_count}"
                            )

                        # Each table is committed independently. A failure in a later
                        # table does not roll back tables that already completed.
                        target_connection.commit()
                        result = {
                            "source": config.source,
                            "target": config.target,
                            "write_mode": config.write_mode,
                            "migrated_rows": migrated_count,
                            "target_rows": target_count,
                        }
                        results.append(result)
                        LOGGER.info("Migration completed: %s", result)

            return results
        except Exception:
            target_connection.rollback()
            raise
        finally:
            target_connection.close()
            source_connection.close()

    migrate_tables()


snowflake_to_snowflake2()
