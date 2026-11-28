{#- Load = pure COPY. Snowflake tracks loaded files, so re-runs load 0 rows (idempotent). -#}
{% macro copy_into_raw() %}
  {% set sql %}
    copy into {{ source('raw', 'indicators') }} (src_file, payload)
    from (select metadata$filename, $1 from @{{ target.database }}.RAW.BRONZE_STAGE)
    file_format = (type = json)
    on_error = 'abort_statement';
  {% endset %}
  {% set results = run_query(sql) %}
  {% set cols = results.column_names | map('lower') | list %}
  {% set ns = namespace(files=0, rows=0) %}
  {% if 'rows_loaded' in cols %}
    {% for row in results.rows %}
      {% set ns.files = ns.files + 1 %}
      {% set ns.rows = ns.rows + (row[cols.index('rows_loaded')] | int) %}
    {% endfor %}
  {% endif %}
  {{ log("COPY INTO raw.indicators done: " ~ ns.files ~ " file(s), " ~ ns.rows ~ " row(s) loaded", info=True) }}
{% endmacro %}
