-- Same logic as the three Phase 3 dbt models, as plain SQL for a Snowsight worksheet.
-- Run it ONLY if you are not using dbt in Workspaces (otherwise dbt builds these for you).
-- Needs the Phase 2 view analytics.stg_ping_store_matches and raw.stores.
USE WAREHOUSE geopulse_wh;
CREATE SCHEMA IF NOT EXISTS geopulse.analytics;
USE SCHEMA geopulse.analytics;

CREATE OR REPLACE TABLE fct_store_overlap AS
WITH visits AS (
    SELECT DISTINCT store_id, device_id, time_window
    FROM (
        SELECT store_id, device_id,
               CASE WHEN hour_of_day BETWEEN 7 AND 9   THEN 'morning'
                    WHEN hour_of_day BETWEEN 17 AND 19 THEN 'evening' END AS time_window
        FROM stg_ping_store_matches
        UNION ALL
        SELECT store_id, device_id, 'all' FROM stg_ping_store_matches
    ) u
    WHERE time_window IS NOT NULL
),
people_per_store AS (
    SELECT store_id, time_window, COUNT(DISTINCT device_id) AS people FROM visits GROUP BY 1, 2
),
shared AS (
    SELECT a.store_id AS store_a, b.store_id AS store_b, a.time_window,
           COUNT(DISTINCT a.device_id) AS people_both
    FROM visits a JOIN visits b
      ON a.device_id = b.device_id AND a.time_window = b.time_window AND a.store_id <> b.store_id
    GROUP BY 1, 2, 3
),
all_pairs AS (
    SELECT a.store_id AS store_a, b.store_id AS store_b, w.time_window
    FROM geopulse.raw.stores a
    CROSS JOIN geopulse.raw.stores b
    CROSS JOIN (SELECT 'morning' AS time_window UNION ALL SELECT 'evening' UNION ALL SELECT 'all') w
    WHERE a.store_id <> b.store_id
)
SELECT p.store_a, p.store_b, p.time_window,
       COALESCE(pa.people, 0) AS people_at_a,
       COALESCE(pb.people, 0) AS people_at_b,
       COALESCE(s.people_both, 0) AS people_both,
       ROUND(100 * COALESCE(s.people_both, 0) / NULLIF(pa.people, 0), 1) AS overlap_pct_of_a
FROM all_pairs p
LEFT JOIN people_per_store pa ON pa.store_id = p.store_a AND pa.time_window = p.time_window
LEFT JOIN people_per_store pb ON pb.store_id = p.store_b AND pb.time_window = p.time_window
LEFT JOIN shared s ON s.store_a = p.store_a AND s.store_b = p.store_b AND s.time_window = p.time_window;

CREATE OR REPLACE TABLE fct_multi_store_share AS
WITH per_device AS (
    SELECT device_id, COUNT(DISTINCT store_id) AS stores_visited
    FROM stg_ping_store_matches GROUP BY 1
)
SELECT stores_visited, COUNT(*) AS devices,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_devices
FROM per_device GROUP BY 1 ORDER BY 1;

CREATE OR REPLACE TABLE fct_hex_hourly_footfall AS
SELECT LOWER(H3_POINT_TO_CELL_STRING(geog, 9)) AS hex_id,        -- 9 = hexagon size (170 m)
       HOUR(ts_local) AS hour_of_day,
       DATEADD(hour, HOUR(ts_local), TO_TIMESTAMP_NTZ('2008-01-01 00:00:00')) AS typical_day_ts,
       COUNT(DISTINCT device_id) AS unique_visitors,
       COUNT(*) AS pings
FROM geopulse.raw.pings
GROUP BY 1, 2, 3
HAVING COUNT(DISTINCT device_id) >= 2;

CREATE OR REPLACE TABLE fct_hex_period_footfall AS
WITH p AS (
    SELECT LOWER(H3_POINT_TO_CELL_STRING(geog, 9)) AS hex_id,     -- 9 = hexagon size (170 m)
           HOUR(ts_local) AS h, device_id
    FROM geopulse.raw.pings
),
combined AS (
    SELECT hex_id, 'h' || LPAD(h::VARCHAR, 2, '0') AS period, h AS hour_of_day,
           COUNT(DISTINCT device_id) AS unique_visitors, COUNT(*) AS pings
    FROM p GROUP BY 1, 2, 3
    UNION ALL
    SELECT hex_id, 'morning', CAST(NULL AS NUMBER), COUNT(DISTINCT device_id), COUNT(*)
    FROM p WHERE h BETWEEN 7 AND 9 GROUP BY 1
    UNION ALL
    SELECT hex_id, 'evening', CAST(NULL AS NUMBER), COUNT(DISTINCT device_id), COUNT(*)
    FROM p WHERE h BETWEEN 17 AND 19 GROUP BY 1
    UNION ALL
    SELECT hex_id, 'all', CAST(NULL AS NUMBER), COUNT(DISTINCT device_id), COUNT(*)
    FROM p GROUP BY 1
)
SELECT * FROM combined WHERE unique_visitors >= 2;

-- Check (should return 0 rows)
SELECT * FROM fct_store_overlap
WHERE people_both > people_at_a OR overlap_pct_of_a < 0 OR overlap_pct_of_a > 100;
