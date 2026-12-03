{{ config(materialized='view') }}

select
    *,
    close_price / lag(close_price, 1) over (partition by ticker order by trade_date) - 1 as return_1d,
    close_price / lag(close_price, 5) over (partition by ticker order by trade_date) - 1 as return_5d,
    close_price / lag(close_price, 20) over (partition by ticker order by trade_date) - 1 as return_20d
from {{ ref('stg_stock_prices_daily') }}
