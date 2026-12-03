import json  # 1. Import the JSON module
import pendulum
from datetime import datetime
from airflow.decorators import dag
from airflow.providers.http.operators.http import SimpleHttpOperator


@dag(
    start_date=pendulum.datetime(2026, 8, 1, tz="Asia/Seoul"),
   # schedule="0 9 * * 1-5",
   schedule="*/10 * * * *", 
   catchup=False,
    tags=["trading"],
)
def trading_dag():

    run_agent = SimpleHttpOperator(
        task_id="run_trading_agent",
        http_conn_id="trading_agent_api",
        endpoint="run-batch",
        method="POST",
        headers={"Content-Type": "application/json"},
        # 2. Serialize the payload with json.dumps() before sending it
        data=json.dumps({"symbols": ["044380", "000660"]}),
        response_check=lambda response: response.status_code == 200,
    )


trading_dag()
