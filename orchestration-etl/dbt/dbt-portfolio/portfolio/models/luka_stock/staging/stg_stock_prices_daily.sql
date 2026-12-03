{{ config(materialized='view') }}

with typed as (
    select
        upper(trim(ticker)) as ticker,
        cast(trade_date as date) as trade_date,
        cast(open_price as float) as open_price,
        cast(high_price as float) as high_price,
        cast(low_price as float) as low_price,
        cast(close_price as float) as close_price,
        cast(volume as number(38, 0)) as volume
    from {{ source('luka_stock', 'stock_prices_daily') }}
)

select *
from typed
where ticker <> ''
    and trade_date is not null
    and open_price > 0
    and high_price > 0
    and low_price > 0
    and close_price > 0
    and volume >= 0
