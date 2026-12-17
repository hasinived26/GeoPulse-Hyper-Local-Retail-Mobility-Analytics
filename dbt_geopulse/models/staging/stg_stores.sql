select
    cast(store_id as varchar) as store_id,
    name                      as store_name,
    lat,
    lon
from {{ source('raw', 'stores') }}
