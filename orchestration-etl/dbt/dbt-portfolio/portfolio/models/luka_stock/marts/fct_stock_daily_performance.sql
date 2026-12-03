select
    *,
    case
        when count(close_price) over (
            partition by ticker order by trade_date rows between 19 preceding and current row
        ) = 20 then avg(close_price) over (
            partition by ticker order by trade_date rows between 19 preceding and current row
        )
    end as sma_20d,
    case
        when count(return_1d) over (
            partition by ticker order by trade_date rows between 19 preceding and current row
        ) = 20 then stddev_samp(return_1d) over (
            partition by ticker order by trade_date rows between 19 preceding and current row
        )
    end as volatility_20d
from {{ ref('int_stock_daily_returns') }}
