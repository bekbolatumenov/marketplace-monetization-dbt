select
    cast(purchase_id as bigint) as purchase_id,
    cast(specialist_id as bigint) as specialist_id,
    cast(purchased_at as timestamp) as purchased_at,
    cast(plan_days as integer) as plan_days,
    cast(tariff_tier as varchar) as tariff_tier,
    cast(payment_amount_usd as double) as payment_amount_usd,
    cast(bonus_amount_usd as double) as bonus_amount_usd,
    cast(is_recurring as boolean) as is_recurring,
    cast(status as varchar) as status
from {{ source('raw_marketplace', 'tariff_purchases') }}
