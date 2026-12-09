-- Evening cannibalization: same logic as the morning check, for the evening commute (16:00-19:00).
-- Compare with STORE_OVERLAP (morning) to see whether the overlap pattern changes through the day.
USE SCHEMA GEOPULSE.RAW;

CREATE OR REPLACE TABLE STORE_OVERLAP_EVENING AS
WITH evening AS (
  SELECT DISTINCT store_id, device_id
  FROM PING_STORE_HITS
  WHERE HOUR(ping_ts) BETWEEN 16 AND 18
),
base AS (
  SELECT store_id, COUNT(*) AS evening_devices FROM evening GROUP BY 1
)
SELECT c.store_id AS candidate,
       e.store_id AS existing,
       b.evening_devices AS existing_evening_devices,
       COUNT(DISTINCT ec.device_id) AS shared_devices,
       ROUND(100 * COUNT(DISTINCT ec.device_id) / b.evening_devices, 1) AS pct_intercepted
FROM STORES c
CROSS JOIN STORES e
JOIN base b ON b.store_id = e.store_id
JOIN evening ee ON ee.store_id = e.store_id
LEFT JOIN evening ec ON ec.store_id = c.store_id AND ec.device_id = ee.device_id
WHERE c.status = 'candidate' AND e.status = 'existing'
GROUP BY 1, 2, 3;

-- Morning vs evening side by side
SELECT m.existing,
       m.pct_intercepted AS morning_pct,
       v.pct_intercepted AS evening_pct
FROM STORE_OVERLAP m
JOIN STORE_OVERLAP_EVENING v ON v.existing = m.existing
ORDER BY m.existing;
