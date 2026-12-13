"""Distributed 500 m catchment join with Apache Sedona (PySpark), the scalable alternative to the
Snowflake ST_DWITHIN join used in this project. Written for Sedona 1.6.x; NOT executed in this project yet.
Run:  spark-submit --packages org.apache.sedona:sedona-spark-shaded-3.5_2.12:1.6.1,org.datasyslab:geotools-wrapper:1.6.1-28.2 \
        spark/sedona_catchment_join.py --pings data_mock/pings.csv.gz --stores data_mock/stores.csv --out output_sedona
"""
import argparse
from sedona.spark import SedonaContext

UTM = "EPSG:32643"   # metric CRS for this study area (UTM zone 43N); change it for another city
RADIUS_M = 500

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pings", required=True)
    ap.add_argument("--stores", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    sedona = SedonaContext.create(SedonaContext.builder().appName("geopulse-catchment-join").getOrCreate())

    sedona.read.option("header", True).csv(a.pings).selectExpr(
        "device_id", "CAST(ping_ts AS timestamp) AS ping_ts",
        "CAST(lat AS double) AS lat", "CAST(lon AS double) AS lon",
        "ST_Point(CAST(lon AS double), CAST(lat AS double)) AS geom").createOrReplaceTempView("pings")

    sedona.read.option("header", True).csv(a.stores).createOrReplaceTempView("stores_raw")
    # Catchment: project to metres, buffer by 500 m, project back to WGS84
    sedona.sql(f"""
        SELECT store_id,
               ST_Transform(ST_Buffer(ST_Transform(ST_Point(CAST(lon AS double), CAST(lat AS double)),
                            'EPSG:4326', '{UTM}'), {RADIUS_M}), '{UTM}', 'EPSG:4326') AS catchment
        FROM stores_raw""").createOrReplaceTempView("catchments")

    hits = sedona.sql("""
        SELECT p.device_id, p.ping_ts, p.lat, p.lon, c.store_id
        FROM pings p JOIN catchments c ON ST_Contains(c.catchment, p.geom)""")
    hits.write.mode("overwrite").parquet(a.out)
    print("hits written to", a.out)

if __name__ == "__main__":
    main()
