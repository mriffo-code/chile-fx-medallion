-- Daily value per indicator with the previous observation and the % change.
-- prev_value is the previous *published* value (business days for dolar/euro).
with daily as (

    select indicator_code, obs_date, value
    from {{ ref('stg_indicators') }}

)

select
    indicator_code,
    obs_date,
    value,
    lag(value) over (partition by indicator_code order by obs_date) as prev_value,
    iff(prev_value is null or prev_value = 0, null, value / prev_value - 1)::number(18, 6)
        as pct_change
from daily
