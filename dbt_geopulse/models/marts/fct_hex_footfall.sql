-- Hourly footfall on H3 hexagons (resolution 9), used by the Kepler.gl map.
-- Output columns match dashboard/public/data/hex_footfall.csv: hex_id, hour_ts, unique_visitors.
select
    h3_point_to_cell_string(to_geography(st_makepoint(lon, lat)), 9) as hex_id,
    hour_ts,
    count(distinct device_id) as unique_visitors
from {{ ref('stg_ping_store_hits') }}
group by 1, 2
