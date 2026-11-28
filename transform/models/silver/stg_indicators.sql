{{
  config(
    materialized='incremental',
    unique_key=['indicator_code', 'obs_date'],
    incremental_strategy='merge'
  )
}}

-- One row per indicator per observation date, typed and deduplicated.
-- Every bronze file carries the full year series, so the same (indicator, date)
-- appears in many files: keep the most recently loaded value.

with src as (

    select src_file, loaded_at, payload
    from {{ source('raw', 'indicators') }}
    {% if is_incremental() %}
    where loaded_at > (select max(loaded_at) from {{ this }})
    {% endif %}

),

flattened as (

    select
        src.payload:codigo::string            as indicator_code,
        src.payload:nombre::string            as indicator_name,
        src.payload:unidad_medida::string     as unit,
        -- fecha is midnight Chile time expressed in UTC (e.g. 2026-11-27T03:00:00Z)
        to_date(left(p.value:fecha::string, 10)) as obs_date,
        p.value:valor::number(18, 4)          as value,
        src.loaded_at,
        src.src_file
    from src,
        lateral flatten(input => src.payload:serie) as p

)

select *
from flattened
qualify row_number() over (
    partition by indicator_code, obs_date
    order by loaded_at desc, src_file desc
) = 1
