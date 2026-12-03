# Batch API Service

This FastAPI service receives batch requests from Airflow or other callers and publishes named Celery tasks through Redis. It validates request bodies with Pydantic and returns a job acknowledgment while the LangGraph worker runs the workflow in a separate process.

## Request flow

1. Airflow sends an HTTP request to a batch endpoint.
2. FastAPI validates the payload, generates a `job_id`, and records the submission in memory.
3. Celery publishes the task to the Redis broker. The API returns `job_id` and `status: "QUEUED"` after publication.
4. The LangGraph worker consumes the task and invokes the matching workflow. Follow execution in the worker logs and check the output documented by the [LangGraph module](../../ai-agent/langgraph/README.md).

The API's `job_id` identifies an in-memory submission. Celery assigns its own task ID.

## Batch endpoints

| Endpoint | Request body | Celery task |
| --- | --- | --- |
| `POST /run-batch` | Required `symbols` array of strings | `trading.execute` |
| `POST /report-batch` | None | `report.execute2` |
| `POST /macro-batch` | Optional `as_of` string | `macro.execute` |
| `POST /senario-batch-kor` | None | `trading.buy1.senario.execute` |
| `POST /senario-batch-us` | None | `trading.buy2.senario.execute` |
| `POST /senario-batch-buy3` | None | `trading.buy3.senario.execute` |
| `POST /senario-batch-buy4` | None | `trading.buy4.senario.execute` |

The public LangGraph worker registers the report, macro, and scenario tasks. End-to-end execution of `/run-batch` requires a worker that registers `trading.execute`.

## Run locally

Use Python 3.13 or later and start a local Redis instance on port `6379`. From the repository root, run the following in a shell with an active Python virtual environment.

```bash
cd "API Services/fastapi"
python -m pip install "fastapi[standard]>=0.115.12" "celery>=5.6.3" "redis>=8.1.0"
export CELERY_BROKER_URL="redis://localhost:6379/0"
export CELERY_RESULT_BACKEND="redis://localhost:6379/1"
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

The broker URL uses Redis database `0` for queued tasks, and the result backend uses database `1`. When running the worker alongside this API, configure its `REDIS_URL` base URL as `redis://localhost:6379` so both processes use the same Redis instance. [Celery configuration settings](https://docs.celeryq.dev/en/stable/userguide/configuration.html)

Open `http://127.0.0.1:8000/docs` for the interactive API reference. Use the root endpoint to check that the API process responds, then submit a macro job with a worker configured in your local environment.

```bash
curl http://127.0.0.1:8000/
curl -X POST http://127.0.0.1:8000/macro-batch \
  -H "Content-Type: application/json" \
  --data '{}'
```

```json
{
  "job_id": "00000000-0000-4000-8000-000000000000",
  "status": "QUEUED"
}
```

See the [Airflow DAGs](../../orchestration-etl/airflow/dags/) for scheduled callers and the [LangGraph worker task registry](../../ai-agent/langgraph/src/langgraph_stock/app/tasks.py) for task names and entry points.
