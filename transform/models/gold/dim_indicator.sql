-- One row per indicator: code, display name and unit, taken from the most recent observation
-- (not the latest load, so a backfill of past years can't rename an indicator).
select
    indicator_code,
    indicator_name,
    unit
from {{ ref('stg_indicators') }}
qualify row_number() over (partition by indicator_code order by obs_date desc, loaded_at desc) = 1
