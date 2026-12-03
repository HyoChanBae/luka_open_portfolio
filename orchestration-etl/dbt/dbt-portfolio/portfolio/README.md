# Luka Stock dbt Portfolio

This dbt project turns raw daily stock prices into a Snowflake fact table for historical market analysis. The transformations normalize inputs, calculate returns by ticker, and publish metrics at the ticker and trading-date grain.

## Data Flow

```mermaid
flowchart LR
    raw["STOCK_PRICES_DAILY"] --> staging["stg_stock_prices_daily"]
    staging --> returns["int_stock_daily_returns"]
    returns --> performance["fct_stock_daily_performance"]
```

| Model | Materialization | Transformation |
| --- | --- | --- |
| `stg_stock_prices_daily` | View | Normalizes tickers to uppercase and standardizes date, price, and volume data types. |
| `int_stock_daily_returns` | View | Calculates returns for each stock using closing prices from 1, 5, and 20 trading days earlier. |
| `fct_stock_daily_performance` | Table | Adds the 20-trading-day moving average of closing prices and the sample standard deviation of daily returns. |

## Source Contract

The [Snowflake source definition](models/luka_stock/sources.yml) points to `STOCK_PRICES_DAILY`. A normalized ticker and trading date together identify one row. Use a distinct ticker for each instrument.

| Fields | Expected values |
| --- | --- |
| `ticker` | Instrument identifier. Staging trims whitespace and converts the value to uppercase. |
| `trade_date` | Trading-session date. |
| `open_price`, `high_price`, `low_price`, `close_price` | Positive numeric prices. The high and low must bracket both the open and close. |
| `volume` | Nonnegative trading volume. |

Staging excludes rows with missing tickers or dates, nonpositive or missing prices, or negative or missing volume.

## Metric Definitions

Returns use the current close divided by the close from 1, 5, or 20 observed sessions earlier, minus one. They are stored as decimal fractions, so `0.02` represents 2%. The `sma_20d` metric requires 20 closing prices. The `volatility_20d` metric is the sample standard deviation of 20 daily returns, which requires 21 closing prices. Volatility is expressed per trading session. Metrics are `NULL` until enough observations are available.

## Connect to Snowflake and Run dbt

The [parent project configuration](../pyproject.toml) pins dbt Core and the Snowflake adapter to 1.7.0. The `portfolio` profile and `dw` target match those used by the [Airflow Cosmos DAG](../../../airflow/dags/dag_with_dbt.py).

Configure the connection in a `profiles.yml` file outside the repository. This example uses key-pair authentication.

```yaml
portfolio:
  target: dw
  outputs:
    dw:
      type: snowflake
      account: "{{ env_var('LUKA_SNOWFLAKE_ACCOUNT') }}"
      user: "{{ env_var('LUKA_SNOWFLAKE_USER') }}"
      role: "{{ env_var('LUKA_SNOWFLAKE_ROLE') }}"
      warehouse: "{{ env_var('LUKA_SNOWFLAKE_WAREHOUSE') }}"
      database: "{{ env_var('LUKA_SNOWFLAKE_DATABASE') }}"
      schema: "{{ env_var('LUKA_SNOWFLAKE_SCHEMA') }}"
      private_key_path: "{{ env_var('LUKA_SNOWFLAKE_PRIVATE_KEY_PATH') }}"
      private_key_passphrase: "{{ env_var('DBT_ENV_SECRET_LUKA_SNOWFLAKE_KEY_PASSPHRASE', '') }}"
      threads: 4
```

dbt creates the models in the `database` and `schema` defined in the profile. If the source table lives elsewhere, set `LUKA_STOCK_SOURCE_DATABASE` and `LUKA_STOCK_SOURCE_SCHEMA` to its location. The Snowflake role needs permission to query the source and create views and tables in the target schema.

Run these commands from the directory containing this README.

```sh
dbt parse --target dw
dbt build --target dw --select +fct_stock_daily_performance
```

`dbt parse` checks project configuration and dependencies locally. `dbt build` creates the selected models and runs their data tests against Snowflake. [dbt build reference](https://docs.getdbt.com/reference/commands/build)

## Data Quality

- The staging schema tests that `ticker` and `trade_date` are present.
- The [unique ticker and date check](tests/assert_stock_prices_daily_unique_ticker_date.sql) identifies duplicate rows before the return calculations.
- The [OHLC check](tests/assert_stock_prices_daily_valid_ohlc.sql) flags a low above either the open or close, or a high below either price.

## Query the Fact Table

After the build, run this query in the target Snowflake database and schema.

```sql
select
    ticker,
    trade_date,
    close_price,
    return_1d,
    return_5d,
    return_20d,
    sma_20d,
    volatility_20d
from fct_stock_daily_performance
order by trade_date desc, ticker
limit 50;
```
