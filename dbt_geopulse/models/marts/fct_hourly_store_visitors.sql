-- GRAIN: one row per store per calendar hour.
-- unique_visitors counts DIFFERENT people (not pings) inside the catchment that hour.
select
    m.store_id,
    s.store_name,
    m.hour_start,
    m.hour_of_day,
    count(distinct m.device_id) as unique_visitors,
    count(*)                    as pings
from {{ ref('stg_ping_store_matches') }} m
left join {{ ref('stg_stores') }} s using (store_id)
group by m.store_id, s.store_name, m.hour_start, m.hour_of_day
