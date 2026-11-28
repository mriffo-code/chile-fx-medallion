{#-
  Interview demo for Data Quality gate #2 (`make dq-demo`).
  Injects a NEGATIVE USD value straight into RAW (bypassing gate #1, as a manual
  load or a buggy backfill would), so `dbt build` must fail in SILVER and skip GOLD.
  Usage: dbt run-operation dq_demo --args '{action: insert}'  |  '{action: delete}'
-#}
{% macro dq_demo(action) %}
  {% set tag = 'demo/dq_bad_row.json' %}
  {% if action == 'insert' %}
    {% set sql %}
      insert into {{ source('raw', 'indicators') }} (src_file, payload)
      select '{{ tag }}', parse_json('{"codigo":"dolar","nombre":"Dolar observado","unidad_medida":"Pesos","serie":[{"fecha":"2026-11-28T03:00:00.000Z","valor":-1}]}')
    {% endset %}
  {% elif action == 'delete' %}
    {% set sql %}
      delete from {{ source('raw', 'indicators') }} where src_file = '{{ tag }}'
    {% endset %}
  {% else %}
    {{ exceptions.raise_compiler_error("action must be 'insert' or 'delete'") }}
  {% endif %}
  {% do run_query(sql) %}
  {{ log("dq_demo " ~ action ~ " done (" ~ tag ~ ")", info=True) }}
{% endmacro %}
