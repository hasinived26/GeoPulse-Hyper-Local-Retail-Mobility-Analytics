-- GRAIN: one row per store per hour-of-day (0-23), over all days.
-- people_at_this_hour = different people ever seen there at that time of day.
-- Look for the morning and evening bumps here.
select
    store_id,
    hour_of_day,
    count(distinct device_id) as people_at_this_hour,
    count(*)                  as pings
from {{ ref('stg_ping_store_matches') }}
group by store_id, hour_of_day
