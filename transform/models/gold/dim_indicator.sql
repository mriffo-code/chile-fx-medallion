-- One row per indicator: code, display name and unit, taken from the latest load.
select
    indicator_code,
    indicator_name,
    unit
from {{ ref('stg_indicators') }}
qualify row_number() over (partition by indicator_code order by loaded_at desc, obs_date desc) = 1
