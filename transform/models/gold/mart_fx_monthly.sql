-- Monthly summary per indicator, with month-over-month change of the average.
with monthly as (

    select
        date_trunc('month', obs_date)::date as month,
        indicator_code,
        avg(value)::number(18, 4)    as avg_value,
        min(value)                   as min_value,
        max(value)                   as max_value,
        stddev(value)::number(18, 4) as stddev_value,
        count(*)                     as n_obs
    from {{ ref('fct_indicator_daily') }}
    group by 1, 2

)

select
    month,
    indicator_code,
    avg_value,
    min_value,
    max_value,
    stddev_value,
    n_obs,
    iff(
        lag(avg_value) over (partition by indicator_code order by month) = 0,
        null,
        avg_value / lag(avg_value) over (partition by indicator_code order by month) - 1
    )::number(18, 6) as mom_pct
from monthly
