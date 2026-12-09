select
    p.purchase_id,
    p.specialist_id,
    s.city_tier,
    s.category,
    p.purchased_at,
    p.plan_days,
    p.tariff_tier,
    p.payment_amount_usd,
    p.bonus_amount_usd,
    p.is_recurring,
    {{ row_hash(['p.purchase_id', 'p.specialist_id', 'p.payment_amount_usd', 'p.tariff_tier']) }} as row_fingerprint
from {{ ref('stg_tariff_purchases') }} p
inner join {{ ref('int_specialist_identity_map') }} s
    on p.specialist_id = s.specialist_id
where p.status = 'completed'
