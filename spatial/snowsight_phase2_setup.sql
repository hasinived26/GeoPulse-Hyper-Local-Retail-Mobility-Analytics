-- Run in a Snowsight worksheet (browser). No login from your laptop is needed.
-- The store values below MUST equal data/stores.csv. If you change stores, change them here too.
USE WAREHOUSE geopulse_wh;
USE SCHEMA geopulse.raw;

CREATE OR REPLACE TABLE stores (store_id STRING, name STRING, lat FLOAT, lon FLOAT);
INSERT INTO stores VALUES
  ('A', 'Store A', 39.975, 116.331),
  ('B', 'Store B', 39.982, 116.327);

-- Empty table that the Sedona result file will be uploaded into
CREATE OR REPLACE TABLE ping_store_matches
  (device_id STRING, store_id STRING, ts_local TIMESTAMP_NTZ);

SELECT * FROM stores;   -- latitude about 39.97, longitude about 116.33
