with raw_totals as (
    select round(coalesce(sum(payment_amount_usd), 0.0), 2) as total_usd
    from {{ ref('stg_tariff_purchases') }}
    where status = 'completed'
),
fct_totals as (
    select round(coalesce(sum(payment_amount_usd), 0.0), 2) as total_usd
    from {{ ref('fct_tariff_purchases') }}
)

select
    r.total_usd as raw_completed_usd,
    f.total_usd as fct_usd,
    abs(r.total_usd - f.total_usd) as diff_usd
from raw_totals r
cross join fct_totals f
where abs(r.total_usd - f.total_usd) > 0.01
