with ranked as (
    select
        assignment_id,
        experiment_id,
        specialist_id,
        variant,
        assigned_at,
        assignment_source,
        row_number() over (
            partition by experiment_id, specialist_id
            order by assigned_at desc, assignment_id desc
        ) as assignment_rank,
        count(*) over (
            partition by experiment_id, specialist_id
        ) as raw_assignment_count
    from {{ ref('stg_cohort_assignments') }}
)

select
    assignment_id,
    experiment_id,
    specialist_id,
    variant,
    assigned_at,
    assignment_source,
    raw_assignment_count > 1 as had_duplicate_assignments
from ranked
where assignment_rank = 1
