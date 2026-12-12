
-- =====================================================
-- GeoPulse: PostGIS Spatial Analysis
-- Phase 5
-- =====================================================


-- 1. DISTANCE BETWEEN CONSECUTIVE GPS POINTS
-- Uses LAG() and ST_Distance()

SELECT
    trajectory_id,
    recorded_at,

    LAG(recorded_at) OVER (
        PARTITION BY trajectory_id
        ORDER BY recorded_at
    ) AS previous_timestamp,

    ROUND(
        (
            ST_Distance(
                geom,
                LAG(geom) OVER (
                    PARTITION BY trajectory_id
                    ORDER BY recorded_at
                )
            ) / 1000
        )::numeric,
        6
    ) AS distance_km

FROM gps_points

ORDER BY trajectory_id, recorded_at;


-- 2. FIND GPS POINTS WITHIN 100 METRES
-- Uses ST_DWithin()

SELECT
    point_id,
    trajectory_id,
    latitude,
    longitude,

    ROUND(
        ST_Distance(
            geom,
            ST_SetSRID(
                ST_MakePoint(116.318417, 39.984702),
                4326
            )::geography
        )::numeric,
        2
    ) AS distance_metres

FROM gps_points

WHERE ST_DWithin(
    geom,
    ST_SetSRID(
        ST_MakePoint(116.318417, 39.984702),
        4326
    )::geography,
    100
)

ORDER BY distance_metres;


-- 3. TRAJECTORY BOUNDING BOXES
-- Uses ST_Extent()

SELECT
    trajectory_id,
    COUNT(*) AS total_points,

    ST_Extent(
        geom::geometry
    ) AS bounding_box

FROM gps_points

GROUP BY trajectory_id

ORDER BY trajectory_id;


-- 4. TRAJECTORY CENTROIDS
-- Uses ST_Collect() and ST_Centroid()

SELECT
    trajectory_id,
    COUNT(*) AS total_points,

    ST_AsText(
        ST_Centroid(
            ST_Collect(geom::geometry)
        )
    ) AS centroid,

    ROUND(AVG(latitude)::numeric, 6)
        AS average_latitude,

    ROUND(AVG(longitude)::numeric, 6)
        AS average_longitude

FROM gps_points

GROUP BY trajectory_id

ORDER BY trajectory_id;


-- 5. SPATIAL CLUSTERING USING DBSCAN
-- Uses ST_ClusterDBSCAN()

WITH clustered_points AS (

    SELECT
        point_id,

        ST_ClusterDBSCAN(
            ST_Transform(geom::geometry, 32650),
            eps := 100,
            minpoints := 10
        ) OVER () AS cluster_id

    FROM gps_points

    WHERE is_anomaly = FALSE
)

SELECT
    COALESCE(cluster_id::text, 'Noise') AS cluster,
    COUNT(*) AS total_points

FROM clustered_points

GROUP BY cluster_id

ORDER BY cluster_id;


-- 6. CLUSTER CENTRE AND POINT ANALYSIS

WITH clustered_points AS (

    SELECT
        point_id,
        latitude,
        longitude,
        geom,

        ST_ClusterDBSCAN(
            ST_Transform(geom::geometry, 32650),
            eps := 100,
            minpoints := 10
        ) OVER () AS cluster_id

    FROM gps_points

    WHERE is_anomaly = FALSE
)

SELECT
    cluster_id,
    COUNT(*) AS total_points,

    ROUND(AVG(latitude)::numeric, 6)
        AS average_latitude,

    ROUND(AVG(longitude)::numeric, 6)
        AS average_longitude,

    ST_AsText(
        ST_Centroid(
            ST_Collect(geom::geometry)
        )
    ) AS cluster_centre

FROM clustered_points

WHERE cluster_id IS NOT NULL

GROUP BY cluster_id

ORDER BY total_points DESC;


-- 7. SPATIAL HOTSPOT ANALYSIS
-- Uses ST_SnapToGrid()

SELECT
    ST_AsText(
        ST_SnapToGrid(
            geom::geometry,
            0.001
        )
    ) AS grid_location,

    COUNT(*) AS total_points,

    ROUND(AVG(latitude)::numeric, 6)
        AS average_latitude,

    ROUND(AVG(longitude)::numeric, 6)
        AS average_longitude

FROM gps_points

WHERE is_anomaly = FALSE

GROUP BY grid_location

HAVING COUNT(*) >= 5

ORDER BY total_points DESC

LIMIT 20;
