-- Run each query in Snowsight, then use "Download results" > CSV.

USE WAREHOUSE geopulse_wh;

-- 1) -> hex_hourly.csv   
--    One row per hexagon per period: h00..h23, morning, evening, all.
SELECT hex_id, period, hour_of_day, unique_visitors, pings
FROM geopulse.analytics.fct_hex_period_footfall
ORDER BY hex_id, period;

-- 2) -> stores.csv
SELECT store_id, name, lat, lon, 500 AS radius_m
FROM geopulse.raw.stores
ORDER BY store_id;

-- 3) -> overlap.csv
SELECT store_a, store_b, time_window, people_at_a, people_at_b, people_both, overlap_pct_of_a
FROM geopulse.analytics.fct_store_overlap
ORDER BY store_a, store_b, time_window;

-- Quick look before exporting: how big is query 1?
SELECT COUNT(*) AS rows_in_hex_file, COUNT(DISTINCT hex_id) AS hexagons
FROM geopulse.analytics.fct_hex_period_footfall;