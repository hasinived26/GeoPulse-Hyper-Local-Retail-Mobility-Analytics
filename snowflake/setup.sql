-- GeoPulse: Snowflake setup and analysis (mock data)
-- Run top to bottom in a Snowflake worksheet.

-- 1. Database, schema and raw tables
CREATE DATABASE IF NOT EXISTS GEOPULSE;
CREATE SCHEMA IF NOT EXISTS GEOPULSE.RAW;
USE SCHEMA GEOPULSE.RAW;

CREATE OR REPLACE TABLE RAW_PINGS_STAGE (
  device_id STRING, lat FLOAT, lon FLOAT, ping_ts TIMESTAMP_NTZ
);

CREATE OR REPLACE TABLE STORES (
  store_id STRING, store_name STRING, lat FLOAT, lon FLOAT, status STRING
);

-- 2. Stores (same values as data_mock/stores.csv)
INSERT INTO GEOPULSE.RAW.STORES VALUES
 ('A', 'Store A (existing, centre)',     12.9716, 77.5946, 'existing'),
 ('C', 'Store C (existing, east)',       12.9850, 77.6100, 'existing'),
 ('D', 'Store D (existing, south-west)', 12.9550, 77.5700, 'existing'),
 ('B', 'Store B (candidate, 5th St)',    12.9775, 77.6000, 'candidate');

-- 3. Pings: loaded from data_mock/pings.csv.gz through the Snowflake "Add Data" screen
--    (474,408 rows into RAW_PINGS_STAGE). Then add the GEOGRAPHY column:
CREATE OR REPLACE TABLE RAW_PINGS AS
SELECT device_id, lat, lon, ping_ts,
       ST_MAKEPOINT(lon, lat) AS geog      -- note: longitude first, then latitude
FROM RAW_PINGS_STAGE;

-- 4. 500 m catchment join: which pings fall inside each store's catchment
CREATE OR REPLACE TABLE PING_STORE_HITS AS
SELECT p.device_id, p.lat, p.lon, p.ping_ts, s.store_id
FROM RAW_PINGS p
JOIN STORES s
  ON ST_DWITHIN(p.geog, ST_MAKEPOINT(s.lon, s.lat), 500);

-- 5. Hourly footfall: unique visitors per store per hour
CREATE OR REPLACE TABLE FOOTFALL_HOURLY AS
SELECT store_id,
       DATE_TRUNC('hour', ping_ts) AS hour_ts,
       HOUR(ping_ts) AS hour_of_day,
       COUNT(DISTINCT device_id) AS unique_visitors
FROM PING_STORE_HITS
GROUP BY 1, 2, 3;

-- 6. Cannibalization: share of each existing store's morning (06-09h) visitors
--    who also pass the candidate store
CREATE OR REPLACE TABLE STORE_OVERLAP AS
WITH morning AS (
  SELECT DISTINCT store_id, device_id
  FROM PING_STORE_HITS
  WHERE HOUR(ping_ts) BETWEEN 6 AND 8
),
base AS (
  SELECT store_id, COUNT(*) AS morning_devices FROM morning GROUP BY 1
)
SELECT c.store_id AS candidate,
       e.store_id AS existing,
       b.morning_devices AS existing_morning_devices,
       COUNT(DISTINCT mc.device_id) AS shared_devices,
       ROUND(100 * COUNT(DISTINCT mc.device_id) / b.morning_devices, 1) AS pct_intercepted
FROM STORES c
CROSS JOIN STORES e
JOIN base b ON b.store_id = e.store_id
JOIN morning me ON me.store_id = e.store_id
LEFT JOIN morning mc ON mc.store_id = c.store_id AND mc.device_id = me.device_id
WHERE c.status = 'candidate' AND e.status = 'existing'
GROUP BY 1, 2, 3;

SELECT * FROM STORE_OVERLAP ORDER BY existing;
