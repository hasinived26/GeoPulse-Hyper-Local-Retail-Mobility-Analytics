-- One row per ping that fell inside a store catchment, with the hour worked out.
select
    device_id,
    cast(store_id as varchar)    as store_id,
    ts_local,
    date_trunc('hour', ts_local) as hour_start,
    hour(ts_local)               as hour_of_day
from {{ source('raw', 'ping_store_matches') }}
where device_id is not null
  and store_id  is not null
  and ts_local  is not null
