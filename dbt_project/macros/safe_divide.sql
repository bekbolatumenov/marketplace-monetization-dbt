{% macro safe_divide(numerator, denominator) -%}
    {%- if target.type == 'bigquery' -%}
        safe_divide(cast({{ numerator }} as float64), nullif(cast({{ denominator }} as float64), 0))
    {%- else -%}
        case
            when {{ denominator }} is null or {{ denominator }} = 0 then null
            else cast({{ numerator }} as double) / cast({{ denominator }} as double)
        end
    {%- endif -%}
{%- endmacro %}
