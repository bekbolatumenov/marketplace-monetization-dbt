with monthly_specialist_orders as (
    select
        specialist_id,
        order_month,
        count(*) as order_count,
        count(distinct client_id) as unique_clients,
        sum(order_amount_usd) as total_order_gmv_usd,
        avg(order_amount_usd) as avg_order_usd,
        sum(case when order_status = 'refunded' then 1 else 0 end) as refunded_orders,
        max(created_at) as last_order_at,
        min(created_at) as first_order_at
    from {{ ref('stg_orders') }}
    group by 1, 2
),

scored as (
    select
        specialist_id,
        order_month,
        order_count,
        unique_clients,
        total_order_gmv_usd,
        avg_order_usd,
        {{ safe_divide('order_count', 'unique_clients') }} as orders_per_client,
        case
            when order_count >= 15 and avg_order_usd >= 250.0 then true
            when total_order_gmv_usd >= 5000.0 and order_count >= 12 then true
            when order_count >= 10 and {{ safe_divide('order_count', 'unique_clients') }} >= 2.0 and avg_order_usd >= 200.0 then true
            else false
        end as is_fraud_flagged,
        case
            when order_count >= 15 and avg_order_usd >= 250.0 then 'high_velocity_high_ticket'
            when total_order_gmv_usd >= 5000.0 and order_count >= 12 then 'excessive_monthly_gmv'
            when order_count >= 10 and {{ safe_divide('order_count', 'unique_clients') }} >= 2.0 and avg_order_usd >= 200.0 then 'circular_client_concentration'
            else 'clean'
        end as fraud_rule_triggered
    from monthly_specialist_orders
)

select *
from scored
where is_fraud_flagged
