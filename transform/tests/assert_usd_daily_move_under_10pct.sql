-- USD/CLP never moves 10% in a day; a row here means bad data, not news.
select indicator_code, obs_date, value, prev_value, pct_change
from {{ ref('fct_indicator_daily') }}
where indicator_code = 'dolar'
  and abs(pct_change) > 0.10
