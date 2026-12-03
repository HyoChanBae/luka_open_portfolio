# Luka Trading Platform Web Application

The web application brings investment accounts, holdings, bot performance, and market reports into a single dashboard. Spring MVC handles page and API requests, JSP renders the views, and JDBC connects the application to Snowflake.

## Application Features

| Area | What users can do | Main routes |
| --- | --- | --- |
| Dashboard and accounts | View holdings, account valuations, and portfolio snapshots | `/dashboard`, `/all-accounts` |
| Trading bots and scenarios | Review bot performance and trade history, then explore simulated trading scenarios | `/bots`, `/bots-scenario` |
| Investment planning | Review an investment journal and manage investment goals | `/investment-journal`, `/investment-plan` |
| Market information | Browse economic releases and daily market reports | `/calendar`, `/daily-report` |
| Market quotes | Retrieve current prices, daily price history, and the USD/KRW conversion rate | `/api/stock-prices/latest`, `/api/stock-prices/history`, `/api/exchange-rates/usd-krw` |

## Data and Application Flow

![Batch scheduling, queue processing, Snowflake storage, dbt modeling, and web presentation](docs/batch-execution-data-flow.png)

Airflow schedules batch work. The API and worker modules handle job submission and analysis in the broader system design. The web application queries Snowflake for stored results and uses Korea Investment & Securities (KIS) for the current quotes and history shown in its stock charts.

- [Controllers](luka/src/main/java/com/example/controller/) expose page routes and JSON APIs.
- [Services](luka/src/main/java/com/example/service/) coordinate business logic and external market-data requests.
- [Repositories](luka/src/main/java/com/example/repository/) run SQL against Snowflake.
- [JSP views](luka/src/main/webapp/WEB-INF/views/) render the authenticated dashboard and account pages.

## Build and Run

Use JDK 17 and Maven. From the directory that contains this README, build the application WAR.

```sh
cd luka
mvn package
```

The output is `luka/target/spring-webapp.war`. For local development, set the connection variables below and run `mvn jetty:run` from `luka`. Jetty listens on `http://localhost:8081` by default.

| Setting | Purpose |
| --- | --- |
| `SNOWFLAKE_URL` | Snowflake JDBC URL for the database and schema the application should query. |
| `SNOWFLAKE_USER` | Snowflake user for the JDBC connection. |
| `SNOWFLAKE_PRIVATE_KEY_FILE` | Path to a PKCS#8 private key kept outside the repository. |
| `SNOWFLAKE_PRIVATE_KEY_PASSWORD` | Passphrase for an encrypted private key. |
| `SNOWFLAKE_DRIVER` | Optional override for the default Snowflake JDBC driver class. |

The application expects the account, portfolio, symbol, and reporting tables in the configured Snowflake schema. The [migration scripts](luka/src/main/resources/sql/) cover application schema changes. Provision the base tables and a suitable dataset before running features that query them.

## Market Data and Charts

The Java server authenticates with KIS and retrieves domestic and US quotes. The built-in chart displays daily closing prices and supports selectable date ranges. The optional TradingView integration requires an authorized copy of Advanced Charts. [TradingView installation guide](https://www.tradingview.com/charting-library-docs/latest/quick-start/)

See the [KIS market-data guide](luka/KIS_MARKET_DATA.md) for credential setup, quote and exchange-rate semantics, and offline and live checks.

## Related Components

| Component | Connection to the web application |
| --- | --- |
| [Airflow](../../../orchestration-etl/airflow/README.md) | Schedules batch jobs and dbt transformations. |
| [FastAPI and Celery](../../../API%20Services/fastapi/README.md) | Submit work to the batch queue. |
| [LangGraph](../../../ai-agent/langgraph/README.md) | Runs the market-analysis and buy-signal workflows. For example, the buy-signal service can write results to `BUY_SIGNAL_SNAPSHOTS` when persistence is enabled. |
| [Luka Stock dbt project](../../../orchestration-etl/dbt/dbt-portfolio/portfolio/README.md) | Builds daily performance metrics in Snowflake from the stock price source. |
