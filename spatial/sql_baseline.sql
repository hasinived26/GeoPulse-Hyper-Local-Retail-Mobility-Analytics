-- for the Sedona version. Run AFTER spatial/snowsight_phase2_setup.sql (it creates `stores`).
USE WAREHOUSE geopulse_wh;
USE SCHEMA geopulse.raw;

CREATE OR REPLACE TABLE ping_store_matches_sql AS
SELECT p.device_id, s.store_id, p.ts_local
FROM pings p
JOIN stores s
  ON ST_DWITHIN(p.geog, ST_MAKEPOINT(s.lon, s.lat), 500);   -- 500 = metres; longitude FIRST

-- Compare these numbers with the Sedona summary and crosscheck_local.py [all]
SELECT store_id, COUNT(*) AS dots, COUNT(DISTINCT device_id) AS people
FROM ping_store_matches_sql
GROUP BY store_id
ORDER BY store_id;
