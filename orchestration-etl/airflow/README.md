# Airflow Orchestration

Airflow schedules Luka Trading Platform's market analysis, scenario workflows, and data refreshes. The DAGs use two execution paths. HTTP tasks submit application jobs to FastAPI, where a separate Celery worker processes the queued work. Data tasks collect market information, write to Snowflake, or run dbt models and tests through Astronomer Cosmos.

## Scheduled workflows

The market and reporting DAGs use `Asia/Seoul`. The table lists their schedules as defined in the source.

| DAG | Schedule | Work |
| --- | --- | --- |
| [Trading batch](dags/trading_dag.py) | Every 10 minutes | Calls FastAPI `POST /run-batch` to submit a trading batch. |
| [Korean scenario](dags/senario_kor_dag.py) | 09:30, 11:30, and 14:30 | Calls the Korean market scenario endpoint. |
| [US scenario](dags/senario_us_dag.py) | 01:30, 04:30, and 23:30 | Calls the US market scenario endpoint. |
| [Buy 3](dags/senario_buy3_dag.py) and [Buy 4](dags/senario_buy4_dag.py) scenarios | At the times listed for both markets | Submit the Buy 3 and Buy 4 scenario batches. |
| [Macro analysis](dags/macro_dag.py) | 08:00, 17:00, 20:00, and 22:00 | Calls FastAPI `POST /macro-batch`. |
| [Macro release calendar](dags/macro_calendar_dag.py) | 07:00 and 19:00 | Collects scheduled releases from the US Bureau of Labor Statistics, merges them into Snowflake, and validates the result. |
| [Market report](dags/report_dag.py) | 08:00, 17:00, and 20:00 | Generates market commentary and stores the results in Snowflake. |
| [Current price refresh](dags/update_bot_trade_current_info.py) | Every 30 minutes, Monday through Saturday | Resolves symbols and refreshes market prices used by the trading dashboards. |
| [Bot snapshot](dags/bot_daily_snapshot_dag.py) | 23:50 | Persists a daily snapshot using bot trades and available market prices. |
| [dbt transformations](dags/dag_with_dbt.py) | Daily schedule with a bounded example date range | Renders the portfolio project as Airflow tasks and runs each model's configured tests after the model runs. Review the date range and catchup settings before enabling this DAG. |

## Connections and configuration

| Workflows | Setup |
| --- | --- |
| HTTP batch submissions | Create an HTTP connection named `trading_agent_api` that points to a FastAPI instance reachable from the Airflow worker. Start the application broker and workers with the tasks registered for the routes you plan to run. See the [API service documentation](../../API%20Services/fastapi/README.md) for the endpoints and queue setup. |
| Snowflake tasks | Configure the Snowflake connection IDs referenced by the relevant DAGs and helpers. Grant access to the source and destination objects those tasks use. |
| Macro calendar | Set the optional Airflow Variables `macro_calendar_bls_user_agent` and `macro_calendar_snowflake_table` to override the collector identification and destination table. |
| Bot snapshot | Use the optional Airflow Variables `bot_daily_snapshot_buy_timezone` and `bot_daily_snapshot_price_max_age_hours` to set the trade timestamp timezone and the maximum age of market prices. |
| Market report | Provide `OPENAI_API_KEY` to the Airflow worker. Set `OPENAI_MODEL` to override the model configured by the DAG. |
| Cosmos and dbt | Mount the dbt project at `/opt/airflow/dbt/portfolio` and provide `/opt/airflow/.dbt/profiles.yml` with the `portfolio` profile and `dw` target. Set the source environment variables described in the [dbt project documentation](../dbt/dbt-portfolio/portfolio/README.md) when the source and target schemas differ. |

## Local startup

The [custom image](custom_image/airflow/Dockerfile) starts from Airflow 2.10.4 and includes the Cosmos integration and dbt adapters. The [Compose configuration](docker-compose.yaml) uses the Celery executor with Redis as the Airflow broker and PostgreSQL for Airflow metadata.

1. Set the host-side dbt mount paths in the Compose configuration while keeping the container paths listed above.
2. Use local credentials, and bind published service ports to the loopback interface for development.
3. From this directory, build the image and initialize the metadata database.

```sh
docker build -t airflow_custom ./custom_image/airflow
docker compose up airflow-init
docker compose up -d
docker compose ps
docker compose port airflow-webserver 8080
```

The last command returns the host address for the Airflow UI. New DAGs start paused under the supplied configuration. Check import errors and complete the connection setup for a workflow before enabling it.

```sh
docker compose exec airflow-scheduler airflow dags list-import-errors
docker compose exec airflow-scheduler airflow dags list
```

See the [Airflow Docker Compose guide](https://airflow.apache.org/docs/apache-airflow/2.10.4/howto/docker-compose/index.html) for details on container initialization and the development stack.
