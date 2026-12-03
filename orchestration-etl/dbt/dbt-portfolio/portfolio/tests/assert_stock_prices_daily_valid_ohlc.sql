select
    ticker,
    trade_date,
    open_price,
    high_price,
    low_price,
    close_price
from {{ ref('stg_stock_prices_daily') }}
where low_price > least(open_price, close_price)
    or high_price < greatest(open_price, close_price)
