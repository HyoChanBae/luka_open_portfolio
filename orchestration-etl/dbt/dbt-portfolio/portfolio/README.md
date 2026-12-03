# Luka Stock dbt Portfolio

This dbt project cleans Luka Stock's daily price and volume data in Snowflake and builds a daily fact table for analyzing returns, moving averages, and volatility.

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

The source table `STOCK_PRICES_DAILY` requires `ticker`, `trade_date`, `open_price`, `high_price`, `low_price`, `close_price`, and `volume`. Each model has one row per normalized ticker and trading date. The source must use a distinct ticker for each stock. The staging model excludes rows with missing tickers or dates, nonpositive prices, or negative or missing volume.

Returns are stored as decimal fractions. For example, `0.02` represents 2%. Calculation windows count the observed trading days for each stock. The moving average requires 20 closing prices, while non-annualized volatility requires 20 daily returns calculated from 21 closing prices. Metrics are `NULL` until enough observations are available.

## Connect to Snowflake and Run dbt

Use the parent project's dbt Core and Snowflake adapter 1.7 environment. The `portfolio` profile and `dw` target match those used by the [Airflow Cosmos DAG](../../../airflow/dags/dag_with_dbt.py).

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

`dbt build` builds the models and checks for missing tickers or trading dates, duplicate ticker/date pairs, and invalid ordering among open, high, low, and close prices.
