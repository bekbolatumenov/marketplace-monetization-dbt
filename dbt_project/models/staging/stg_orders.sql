select
    cast(order_id as bigint) as order_id,
    cast(specialist_id as bigint) as specialist_id,
    cast(client_id as bigint) as client_id,
    cast(created_at as timestamp) as created_at,
    date_trunc('month', cast(created_at as timestamp)) as order_month,
    cast(order_amount_usd as double) as order_amount_usd,
    cast(order_status as varchar) as order_status
from {{ source('raw_marketplace', 'orders') }}
