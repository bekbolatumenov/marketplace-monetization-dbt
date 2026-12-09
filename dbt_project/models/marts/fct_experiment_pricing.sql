with cohorts as (
    select
        c.experiment_id,
        c.specialist_id,
        c.variant,
        c.assigned_at,
        c.had_duplicate_assignments,
        s.city_tier,
        s.category
    from {{ ref('int_clean_cohort_assignments') }} c
    inner join {{ ref('int_specialist_identity_map') }} s
        on c.specialist_id = s.specialist_id
    where c.experiment_id = 'exp_pricing_fixed_vs_dynamic'
),

purchases_14d as (
    select
        c.specialist_id,
        count(p.purchase_id) as purchases_14d,
        max(case when p.purchase_id is not null then 1 else 0 end) as converted_14d,
        coalesce(sum(p.payment_amount_usd), 0.0) as revenue_14d_usd
    from cohorts c
    left join {{ ref('fct_tariff_purchases') }} p
        on p.specialist_id = c.specialist_id
       and p.purchased_at >= c.assigned_at
       and p.purchased_at < {{ add_days('c.assigned_at', 14) }}
    group by 1
)

select
    c.experiment_id,
    c.specialist_id,
    c.variant,
    c.assigned_at,
    c.city_tier,
    c.category,
    c.had_duplicate_assignments,
    p.converted_14d,
    p.purchases_14d,
    p.revenue_14d_usd
from cohorts c
inner join purchases_14d p
    on c.specialist_id = p.specialist_id
