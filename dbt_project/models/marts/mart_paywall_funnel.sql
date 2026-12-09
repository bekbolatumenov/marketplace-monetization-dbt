with step_counts as (
    select
        cohort_period,
        count(distinct case when step_name = 'registered' then user_id end) as n_registered,
        count(distinct case when step_name = 'profile_completed' then user_id end) as n_profile_completed,
        count(distinct case when step_name = 'paywall_viewed' then user_id end) as n_paywall_viewed,
        count(distinct case when step_name = 'tariff_purchased' then user_id end) as n_tariff_purchased
    from {{ ref('stg_funnel_events') }}
    group by 1
)

select
    cohort_period,
    n_registered,
    n_profile_completed,
    n_paywall_viewed,
    n_tariff_purchased,
    round(100.0 * {{ safe_divide('n_profile_completed', 'n_registered') }}, 2) as cr_reg_to_profile_pct,
    round(100.0 * {{ safe_divide('n_paywall_viewed', 'n_profile_completed') }}, 2) as cr_profile_to_paywall_pct,
    round(100.0 * {{ safe_divide('n_tariff_purchased', 'n_paywall_viewed') }}, 2) as cr_paywall_to_purchase_pct,
    round(100.0 * {{ safe_divide('n_tariff_purchased', 'n_registered') }}, 2) as overall_14d_activation_pct
from step_counts
order by cohort_period
