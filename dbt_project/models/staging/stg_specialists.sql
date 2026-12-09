select
    cast(specialist_id as bigint) as specialist_id,
    cast(city_tier as varchar) as city_tier,
    cast(category as varchar) as category,
    cast(signup_date as date) as signup_date,
    cast(is_verified as boolean) as is_verified
from {{ source('raw_marketplace', 'specialists') }}
