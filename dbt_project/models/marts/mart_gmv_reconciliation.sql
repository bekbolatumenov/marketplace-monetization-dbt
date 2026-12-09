with orders_annotated as (
    select
        o.order_id,
        o.order_month,
        o.specialist_id,
        o.order_amount_usd,
        o.order_status,
        coalesce(f.is_fraud_flagged, false) as is_fraud_flagged
    from {{ ref('stg_orders') }} o
    left join {{ ref('int_fraud_flags') }} f
        on o.specialist_id = f.specialist_id
       and o.order_month = f.order_month
),

monthly_agg as (
    select
        order_month,
        count(*) as total_orders,
        sum(case when is_fraud_flagged then 1 else 0 end) as fraud_flagged_orders,
        count(distinct case when is_fraud_flagged then specialist_id end) as fraud_flagged_accounts,
        round(sum(order_amount_usd), 2) as reported_gmv_usd,
        round(sum(case when is_fraud_flagged then order_amount_usd else 0.0 end), 2) as fraud_flagged_gmv_usd,
        round(sum(case when not is_fraud_flagged then order_amount_usd else 0.0 end), 2) as clean_gmv_usd
    from orders_annotated
    group by 1
),

with_mom as (
    select
        order_month,
        total_orders,
        fraud_flagged_orders,
        fraud_flagged_accounts,
        reported_gmv_usd,
        fraud_flagged_gmv_usd,
        clean_gmv_usd,
        lag(reported_gmv_usd) over (order by order_month) as prev_reported_gmv_usd,
        lag(clean_gmv_usd) over (order by order_month) as prev_clean_gmv_usd
    from monthly_agg
)

select
    order_month,
    total_orders,
    fraud_flagged_orders,
    fraud_flagged_accounts,
    reported_gmv_usd,
    fraud_flagged_gmv_usd,
    clean_gmv_usd,
    round(100.0 * {{ safe_divide('reported_gmv_usd - prev_reported_gmv_usd', 'prev_reported_gmv_usd') }}, 2) as reported_mom_growth_pct,
    round(100.0 * {{ safe_divide('clean_gmv_usd - prev_clean_gmv_usd', 'prev_clean_gmv_usd') }}, 2) as clean_mom_growth_pct
from with_mom
order by order_month
