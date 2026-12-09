select
    specialist_id,
    revenue_30d_usd,
    revenue_90d_usd,
    recurring_revenue_90d_usd
from {{ ref('fct_experiment_autorenewal') }}
where revenue_90d_usd < revenue_30d_usd - 0.001
   or recurring_revenue_90d_usd > revenue_90d_usd + 0.001
