-- The Snowflake half of the daily refresh
--
-- What it does every night (a chain of three tasks):
--   1. t_refresh_sql_matches : redo the spatial join in plain SQL (ST_DWITHIN) from raw.pings + raw.stores
--   2. t_dbt_build           : run your deployed dbt project (models AND tests)
--                              -> the test "Sedona vs SQL baseline" fails if the uploaded Sedona file is stale
--   3. t_log_checks          : write a few health numbers into ops.run_log

USE ROLE ACCOUNTADMIN;
USE WAREHOUSE geopulse_wh;
CREATE SCHEMA IF NOT EXISTS geopulse.ops;
USE SCHEMA geopulse.ops;

CREATE TABLE IF NOT EXISTS run_log (
    run_at     TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
    check_name STRING,
    value      NUMBER(18, 2),
    ok         BOOLEAN
);

-- 1) ROOT TASK: the schedule lives here (02:30 every day, India time)
CREATE OR REPLACE TASK t_refresh_sql_matches
    WAREHOUSE = geopulse_wh
    SCHEDULE  = 'USING CRON 30 2 * * * Asia/Kolkata'
AS
    CREATE OR REPLACE TABLE geopulse.raw.ping_store_matches_sql AS
    SELECT p.device_id, s.store_id, p.ts_local
    FROM geopulse.raw.pings p
    JOIN geopulse.raw.stores s
      ON ST_DWITHIN(p.geog, ST_MAKEPOINT(s.lon, s.lat), 500);

-- 2) dbt: build every model and run every test
CREATE OR REPLACE TASK t_dbt_build
    WAREHOUSE = geopulse_wh
    AFTER t_refresh_sql_matches
AS
    EXECUTE DBT PROJECT geopulse.analytics.geopulse_dbt ARGS = 'build --target dev';   -- <- change the name if yours differs

-- 3) health numbers
CREATE OR REPLACE TASK t_log_checks
    WAREHOUSE = geopulse_wh
    AFTER t_dbt_build
AS
    INSERT INTO geopulse.ops.run_log (check_name, value, ok)
    SELECT 'pings_rows', COUNT(*), COUNT(*) > 0 FROM geopulse.raw.pings
    UNION ALL
    SELECT 'matches_rows_sedona', COUNT(*), COUNT(*) > 0 FROM geopulse.raw.ping_store_matches
    UNION ALL
    SELECT 'matches_rows_sql', COUNT(*), COUNT(*) > 0 FROM geopulse.raw.ping_store_matches_sql
    UNION ALL
    SELECT 'overlap_rows', COUNT(*), COUNT(*) > 0 FROM geopulse.analytics.fct_store_overlap
    UNION ALL
    SELECT 'hex_rows', COUNT(*), COUNT(*) > 0 FROM geopulse.analytics.fct_hex_period_footfall
    UNION ALL
    SELECT 'sedona_vs_sql_gap_pct',
           ROUND(100 * ABS(a.n - b.n) / NULLIF(b.n, 0), 2),
           ABS(a.n - b.n) <= 0.02 * b.n
    FROM (SELECT COUNT(*) AS n FROM geopulse.raw.ping_store_matches)     a,
         (SELECT COUNT(*) AS n FROM geopulse.raw.ping_store_matches_sql) b;

-- TURN IT ON: resume the children first, the root last
ALTER TASK t_log_checks           RESUME;
ALTER TASK t_dbt_build            RESUME;
ALTER TASK t_refresh_sql_matches  RESUME;

 SELECT name, state, scheduled_time, completed_time, error_message
 FROM TABLE(geopulse.INFORMATION_SCHEMA.TASK_HISTORY(RESULT_LIMIT => 20))
 ORDER BY scheduled_time DESC;

 SELECT * FROM geopulse.ops.run_log ORDER BY run_at DESC, check_name;

-- turn it OFF (saves credits)
ALTER TASK t_refresh_sql_matches SUSPEND;
