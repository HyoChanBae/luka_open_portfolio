"""Capture buy-only scenario portfolios daily at 23:50 Asia/Seoul."""

import logging
from datetime import timedelta

import pendulum
from airflow.decorators import dag, task
from airflow.models import Variable
from airflow.providers.snowflake.hooks.snowflake import SnowflakeHook

from bot_snapshot.service import save_snapshot


@dag(
    dag_id="bot_daily_snapshot",
    start_date=pendulum.datetime(2026, 11, 2, tz="Asia/Seoul"),
    schedule="50 23 * * *",
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=3)},
    tags=["senario_trade", "snapshot", "snowflake"],
)
def bot_daily_snapshot_dag():
    @task
    def capture():
        captured_at = pendulum.now("Asia/Seoul")
        # Live prices and purchases must share the actual capture time, even if
        # the scheduler starts this run after its original scheduled interval.
        snapshot_at = captured_at

        hook = SnowflakeHook(snowflake_conn_id="snowflake_conn136")
        connection = hook.get_conn()
        try:
            result = save_snapshot(
                connection, snapshot_at, captured_at, {},
                buy_timezone=Variable.get(
                    "bot_daily_snapshot_buy_timezone", default_var="Asia/Seoul",
                ),
                price_max_age_hours=int(Variable.get(
                    "bot_daily_snapshot_price_max_age_hours", default_var="72",
                )),
            )
        finally:
            connection.close()
        logging.info("Bot daily snapshot at %s: %s", snapshot_at.isoformat(), result)
        return result

    capture()


bot_daily_snapshot_dag()
