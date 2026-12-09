select
    experiment_id,
    specialist_id,
    count(*) as row_count
from {{ ref('int_clean_cohort_assignments') }}
group by 1, 2
having count(*) > 1
