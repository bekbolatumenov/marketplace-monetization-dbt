select
    cast(assignment_id as bigint) as assignment_id,
    cast(experiment_id as varchar) as experiment_id,
    cast(specialist_id as bigint) as specialist_id,
    cast(variant as varchar) as variant,
    cast(assigned_at as timestamp) as assigned_at,
    cast(assignment_source as varchar) as assignment_source
from {{ source('raw_marketplace', 'cohort_assignments') }}
