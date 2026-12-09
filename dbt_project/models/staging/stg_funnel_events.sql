select
    cast(event_id as bigint) as event_id,
    cast(cohort_period as varchar) as cohort_period,
    cast(user_id as bigint) as user_id,
    cast(step_name as varchar) as step_name,
    cast(event_ts as timestamp) as event_ts
from {{ source('raw_marketplace', 'funnel_events') }}
