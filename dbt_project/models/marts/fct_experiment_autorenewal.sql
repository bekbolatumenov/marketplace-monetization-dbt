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
    where c.experiment_id = 'exp_autorenewal_default'
),

windowed as (
    select
        c.specialist_id,
        max(case
            when p.purchase_id is not null and p.purchased_at < {{ add_days('c.assigned_at', 30) }}
            then 1 else 0
        end) as converted_30d,
        max(case
            when p.purchase_id is not null and p.purchased_at < {{ add_days('c.assigned_at', 90) }}
            then 1 else 0
        end) as converted_90d,
        coalesce(sum(case
            when p.purchased_at < {{ add_days('c.assigned_at', 30) }}
            then p.payment_amount_usd else 0.0
        end), 0.0) as revenue_30d_usd,
        coalesce(sum(case
            when p.purchased_at < {{ add_days('c.assigned_at', 90) }}
            then p.payment_amount_usd else 0.0
        end), 0.0) as revenue_90d_usd,
        coalesce(sum(case
            when p.purchased_at < {{ add_days('c.assigned_at', 90) }} and p.is_recurring
            then p.payment_amount_usd else 0.0
        end), 0.0) as recurring_revenue_90d_usd,
        count(case
            when p.purchased_at < {{ add_days('c.assigned_at', 90) }}
            then p.purchase_id
        end) as purchases_90d
    from cohorts c
    left join {{ ref('fct_tariff_purchases') }} p
        on p.specialist_id = c.specialist_id
       and p.purchased_at >= c.assigned_at
       and p.purchased_at < {{ add_days('c.assigned_at', 90) }}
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
    w.converted_30d,
    w.converted_90d,
    w.revenue_30d_usd,
    w.revenue_90d_usd,
    w.recurring_revenue_90d_usd,
    w.purchases_90d
from cohorts c
inner join windowed w
    on c.specialist_id = w.specialist_id
