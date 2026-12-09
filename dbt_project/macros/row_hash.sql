{% macro row_hash(columns) -%}
    {%- if target.type == 'bigquery' -%}
        to_hex(md5(concat(
            {%- for col in columns -%}
                coalesce(cast({{ col }} as string), '__NULL__'){%- if not loop.last -%}, '|', {%- endif -%}
            {%- endfor -%}
        )))
    {%- else -%}
        md5(concat_ws('|',
            {%- for col in columns -%}
                coalesce(cast({{ col }} as varchar), '__NULL__'){%- if not loop.last -%}, {%- endif -%}
            {%- endfor -%}
        ))
    {%- endif -%}
{%- endmacro %}
