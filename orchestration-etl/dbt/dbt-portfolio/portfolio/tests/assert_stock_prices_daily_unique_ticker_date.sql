select
    ticker,
    trade_date,
    count(*) as row_count
from {{ ref('stg_stock_prices_daily') }}
group by ticker, trade_date
having count(*) > 1
