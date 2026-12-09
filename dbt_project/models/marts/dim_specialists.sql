select
    specialist_id,
    city_tier,
    category,
    signup_date,
    is_verified
from {{ ref('int_specialist_identity_map') }}
