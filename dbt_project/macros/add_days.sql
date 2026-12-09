{% macro add_days(ts_expr, days) -%}
    {%- if target.type == 'bigquery' -%}
        timestamp_add(cast({{ ts_expr }} as timestamp), interval {{ days }} day)
    {%- else -%}
        cast({{ ts_expr }} as timestamp) + interval '{{ days }} days'
    {%- endif -%}
{%- endmacro %}
