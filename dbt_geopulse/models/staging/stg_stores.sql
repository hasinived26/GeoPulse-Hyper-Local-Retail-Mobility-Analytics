select store_id, store_name, lat, lon, lower(status) as status
from {{ source('raw', 'stores') }}
