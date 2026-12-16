"""Find which GPS pings fall inside each store's catchment circle, using Sedona.

Run from the repo root, inside the Spark virtual environment:
    python spatial/spatial_join.py
    python spatial/spatial_join.py --stores data/stores_many.csv --out data/matches_scale

Output: <out>/matches.csv.gz  with columns device_id, store_id, ts_local
"""
import argparse
import csv
import gzip
import time
from pathlib import Path

import pandas as pd
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, StringType, StructField, StructType

from spark_session import get_sedona

GPS_CRS = "EPSG:4326"       # ordinary latitude/longitude
METRIC_CRS = "EPSG:32650"   # UTM zone 50N: a flat local map measured in metres (covers Beijing)
MORNING = (7, 10)           # local hours, same as docs/definitions.md


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stores", default="data/stores.csv")
    ap.add_argument("--radius", type=float, default=500, help="catchment radius in metres")
    ap.add_argument("--out", default="data/matches")
    ap.add_argument("--memory", default="4g", help="Spark driver memory, e.g. 3g or 6g")
    ap.add_argument("--explain", action="store_true", help="print how Spark plans the join")
    args = ap.parse_args()

    started = time.time()
    sedona = get_sedona(driver_memory=args.memory)
    sedona.sparkContext.setLogLevel("ERROR")

    # 1. STORES -> circles. Degrees are not metres, so: flatten to a metric map, buffer, flatten back.
    stores_uri = Path(args.stores).resolve().as_uri()
    stores = sedona.read.csv(stores_uri, header=True, inferSchema=True)
    stores.createOrReplaceTempView("stores")
    sedona.sql(f"""
        SELECT store_id,
               ST_Transform(
                   ST_Buffer(
                       ST_Transform(ST_Point(CAST(lon AS DOUBLE), CAST(lat AS DOUBLE)),
                                    '{GPS_CRS}', '{METRIC_CRS}'),
                       {args.radius}),
                   '{METRIC_CRS}', '{GPS_CRS}') AS catchment
        FROM stores
    """).createOrReplaceTempView("catchments")

    # 2. PINGS -> points. Spark reads the per-user files lazily, a piece at a time.
    schema = StructType([
        StructField("device_id", StringType()),
        StructField("lat", DoubleType()),
        StructField("lon", DoubleType()),
        StructField("ts_local", StringType()),
    ])
    ping_files = sorted(Path("data/processed").glob("*.csv.gz"))
    if not ping_files:
        raise FileNotFoundError("No processed ping files found in data/processed")
    n_files = len(ping_files)
    pings_uris = [ping_file.resolve().as_uri() for ping_file in ping_files]
    pings = (sedona.read.csv(pings_uris, header=True, schema=schema)
             .withColumn("geom", F.expr("ST_Point(lon, lat)")))   # longitude FIRST
    pings.createOrReplaceTempView("pings")

    # 3. THE SPATIAL JOIN: keep a ping only if it lies inside a catchment.
    matches = sedona.sql("""
        SELECT p.device_id, c.store_id, p.ts_local
        FROM pings p
        JOIN catchments c ON ST_Contains(c.catchment, p.geom)
    """)
    if args.explain:
        matches.explain()

    # 4. Stream the (small) result to disk one row at a time, so memory stays flat.
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "matches.csv.gz"
    n_rows = 0
    with gzip.open(out_file, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["device_id", "store_id", "ts_local"])
        for row in matches.toLocalIterator():
            writer.writerow([row["device_id"], row["store_id"], row["ts_local"]])
            n_rows += 1

    print(f"\nRead {n_files} user files. Wrote {n_rows:,} matching pings to {out_file}")
    print(f"Took {time.time() - started:.0f} seconds\n")

    # 5. Summary, laid out like crosscheck_local.py so you can compare line by line.
    res = pd.read_csv(out_file, dtype={"device_id": str, "store_id": str})
    res["hour"] = pd.to_datetime(res["ts_local"]).dt.hour
    morning = res[(res["hour"] >= MORNING[0]) & (res["hour"] < MORNING[1])]
    for label, d in (("all", res), ("morning", morning)):
        s = d.groupby("store_id").agg(dots=("device_id", "size"), people=("device_id", "nunique"))
        print(f"[{label}]")
        print(s.head(20).to_string())
        print()
    people = {w: {sid: set(g["device_id"]) for sid, g in d.groupby("store_id")}
              for w, d in (("all", res), ("morning", morning))}
    for w in ("all", "morning"):
        a, b = people[w].get("A", set()), people[w].get("B", set())
        if a and b:
            both = a & b
            print(f"[{w}] people at BOTH A and B: {len(both)} = {100 * len(both) / len(a):.1f}% of A's people")


if __name__ == "__main__":
    main()
