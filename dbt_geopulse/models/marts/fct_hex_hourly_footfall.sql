-- GRAIN: one row per H3 hexagon per hour-of-day (a "typical day" over all days of data).
-- Resolution 9 hexagons are about 170 m on a side. Change it with --vars '{h3_resolution: 8}'.
-- typical_day_ts puts every hour on one fake date so Kepler.gl's time slider can animate 24 hours.
-- Hexagons with fewer than min_visitors different people are dropped (noise, and one person's route).
select
    lower(h3_point_to_cell_string(geog, {{ var('h3_resolution', 9) }})) as hex_id,
    hour(ts_local)                                                      as hour_of_day,
    dateadd(hour, hour(ts_local), to_timestamp_ntz('2008-01-01 00:00:00')) as typical_day_ts,
    count(distinct device_id)                                           as unique_visitors,
    count(*)                                                            as pings
from {{ source('raw', 'pings') }}
group by 1, 2, 3
having count(distinct device_id) >= {{ var('min_visitors', 2) }}
