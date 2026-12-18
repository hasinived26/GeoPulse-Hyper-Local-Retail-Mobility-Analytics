-- GRAIN: one row per "number of different stores a person visited".
-- Answers: of the people seen at any store, what % visited more than one?
with per_device as (
    select device_id, count(distinct store_id) as stores_visited
    from {{ ref('stg_ping_store_matches') }}
    group by 1
)
select
    stores_visited,
    count(*) as devices,
    round(100 * count(*) / sum(count(*)) over (), 1) as pct_of_devices
from per_device
group by 1
order by 1
