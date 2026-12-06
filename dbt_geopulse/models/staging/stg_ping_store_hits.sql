-- Clean pings that fall inside a store's 500 m catchment
select distinct
    device_id,
    store_id,
    ping_ts,
    date_trunc('hour', ping_ts) as hour_ts,
    lat,
    lon
from {{ source('raw', 'ping_store_hits') }}
where device_id is not null
  and ping_ts is not null
