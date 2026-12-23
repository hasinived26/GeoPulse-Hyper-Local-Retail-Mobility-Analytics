-- GRAIN: one row per H3 hexagon per "period".
-- period is one of: h00 ... h23 (one hour of the day), morning (07-09), evening (17-19), all.
-- The map filters on this column, so each hexagon appears once per period: no double counting.
-- Resolution 9 hexagons are about 170 m on a side (change with --vars '{h3_resolution: 8}').
-- Hexagons with fewer than min_visitors different people are dropped (noise).
with p as (
    select
        lower(h3_point_to_cell_string(geog, {{ var('h3_resolution', 9) }})) as hex_id,
        hour(ts_local) as h,
        device_id
    from {{ source('raw', 'pings') }}
),

hourly as (
    select hex_id,
           'h' || lpad(h::varchar, 2, '0') as period,
           h as hour_of_day,
           count(distinct device_id) as unique_visitors,
           count(*) as pings
    from p
    group by 1, 2, 3
),

morning as (
    select hex_id, 'morning' as period, cast(null as number) as hour_of_day,
           count(distinct device_id) as unique_visitors, count(*) as pings
    from p where h between 7 and 9 group by 1
),

evening as (
    select hex_id, 'evening' as period, cast(null as number) as hour_of_day,
           count(distinct device_id) as unique_visitors, count(*) as pings
    from p where h between 17 and 19 group by 1
),

all_day as (
    select hex_id, 'all' as period, cast(null as number) as hour_of_day,
           count(distinct device_id) as unique_visitors, count(*) as pings
    from p group by 1
),

combined as (
    select * from hourly
    union all select * from morning
    union all select * from evening
    union all select * from all_day
)

select *
from combined
where unique_visitors >= {{ var('min_visitors', 2) }}
