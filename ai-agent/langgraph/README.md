# LangGraph Stock Agent

The stock agent runs buy-signal scoring, macroeconomic analysis, market reporting, and trading simulations for Luka Trading Platform. LangGraph models the scoring and analysis workflows as steps that share state. Celery workers handle scheduled jobs dispatched by the [FastAPI service](../../API%20Services/fastapi/README.md).

## Workflows

| Workflow | Inputs and processing | Output |
| --- | --- | --- |
| [Buy-signal scoring](src/langgraph_stock/app/services/buy_signal_service.py) | Accepts a JSON payload or builds one from a ticker using yfinance. Scores market conditions, price trends, company growth, and available portfolio data, then applies risk limits. | A JSON result with component scores, a decision, the proposed buy ratio, and supporting reasons. Snowflake persistence is optional. |
| [Macroeconomic analysis](src/langgraph_stock/app/services/macro_service.py) | Collects market and FRED data in parallel. The [macro graph](src/langgraph_stock/app/graphs/macro_agent.py) evaluates rates, inflation, the dollar, oil, and employment to classify the economic regime and rank sectors. | A narrative that explains the computed results, stored in Snowflake's `MARKET_REPORTS` with the symbol `MACRO`. |
| [Market flow reporting](src/langgraph_stock/app/services/report_service2.py) | Collects prices, news, and prior report context, extracts structured facts, and drafts a narrative. The workflow saves the draft if revision fails. | A `MARKET` entry in `MARKET_REPORTS`, with the supporting context stored alongside the report. |
| Trading simulations | Scenario graphs select candidates and record simulated picks and orders. | Scenario records in Snowflake. |

The macro pipeline checks data coverage before generating a narrative. When three or more of the five indicator groups are missing, the graph returns the missing groups and skips report generation.

```mermaid
flowchart LR
    start([Start]) --> market[Collect market data]
    start --> fred[Collect FRED data]
    market --> axes[Compute macro indicators]
    fred --> axes
    axes --> coverage{Enough data?}
    coverage -->|Yes| regime[Classify regime and rank sectors]
    coverage -->|Three or more groups missing| skip[Return missing indicators]
    regime --> report[Write report from computed data]
    report --> save[Save to Snowflake]
```

## Run buy-signal scoring locally

Use Python 3.12 and `uv` from this module directory. Set `PYTHONPATH` because the workflow modules import `app` from `src/langgraph_stock`.

```bash
uv sync
export PYTHONPATH=src/langgraph_stock
uv run python -m app.services.buy_signal_service --input buy_signal_input.example.json --no-save
```

```powershell
uv sync
$env:PYTHONPATH = "src\langgraph_stock"
uv run python -m app.services.buy_signal_service --input buy_signal_input.example.json --no-save
```

The [sample payload](buy_signal_input.example.json) uses fixed inputs to exercise the scoring graph. `--no-save` keeps the result in the command output. Use `--symbol` in place of `--input` to fetch market and company inputs from yfinance.

```bash
uv run python -m app.services.buy_signal_service --symbol NVDA --no-save
```

A ticker-only run uses a neutral portfolio score of 10 and skips account-based risk checks. Provide `--current-weight`, `--target-weight`, and `--cash-ratio` together to use account inputs. Weights, cash ratios, and drawdowns use percentage units.

```bash
uv run python -m app.services.buy_signal_service --symbol NVDA --no-save \
  --current-weight 5 --target-weight 10 --cash-ratio 25 \
  --max-weight 15 --portfolio-drawdown -6.5
```

To call the scoring workflow from Python, pass a mapping with the same fields as the sample payload.

```python
import json
from pathlib import Path

from app.services.buy_signal_service import execute_buy_signal_logic

payload = json.loads(Path("buy_signal_input.example.json").read_text(encoding="utf-8"))
result = execute_buy_signal_logic(payload, persist=False)
print(result["decision"])
```

## Configure services and persistence

The module loads configuration from environment variables and a local `.env` file alongside `pyproject.toml`. Store actual credentials outside version control.

| Configuration | Purpose |
| --- | --- |
| `REDIS_URL` | Base Redis URL for the Celery worker. The application uses database `0` for the broker and database `1` for results. |
| `OPENAI_API_KEY` | Initializes the OpenAI client used by the reporting and LLM-based selection workflows. |
| `FRED_API_KEY` | Enables FRED data collection for macroeconomic analysis. |
| `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_DATABASE`, `SNOWFLAKE_SCHEMA`, `SNOWFLAKE_WAREHOUSE`, `SNOWFLAKE_ROLE` | Configure Snowflake persistence and access to market report context. |
| `SNOWFLAKE_PASSWORD`, `SNOWFLAKE_AUTHENTICATOR` | Password authentication settings for Snowflake. |
| `SNOWFLAKE_PRIVATE_KEY_FILE`, `SNOWFLAKE_PRIVATE_KEY_PASSWORD` | Key-pair authentication settings for Snowflake. Set the passphrase for an encrypted key. |

For report workflows, apply the [Snowflake DDL](src/langgraph_stock/app/db/ddl.sql) to the database and schema used by the worker. Buy-signal scoring creates `BUY_SIGNAL_SNAPSHOTS` on the first saved run. Use the following command to create the table separately.

```bash
uv run python -m app.services.buy_signal_service --init-db
```

The macro service also supports `--dry` for bundled market and FRED inputs and `--data` for a quantitative run using current data. The service initializes its OpenAI client at import time, so configure `OPENAI_API_KEY` before launching the module.

```bash
uv run python -m app.services.macro_service --dry
```

## Start the batch worker

The [Celery task registry](src/langgraph_stock/app/tasks.py) registers market reports, macroeconomic reports, and four trading simulations. The worker and the API publisher must use the same Redis broker. Full worker startup also loads stock integrations that read a local `~/KIS/config/kis_devlp.yaml` file. Configure the Snowflake tables and applicable strategy bot IDs before dispatching scenario tasks. The relevant `TRADING_BUY1_BOT_ID` through `TRADING_BUY5_BOT_ID` values are positive integers. Configure `JEV_API_URL` for workflows that use a hosted Jev key.

```bash
export PYTHONPATH=src/langgraph_stock
uv run python -m celery -A app.celery_app:celery_app worker --loglevel=INFO
```
