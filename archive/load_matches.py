"""Load stores and Sedona matches into Snowflake (main venv, not the Spark venv).

    python spatial/load_matches.py --stores-only     # just raw.stores (for the SQL baseline)
    python spatial/load_matches.py                   # raw.stores AND raw.ping_store_matches
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingestion"))
from importlib import import_module

get_connection = import_module("snowflake_conn").get_connection

ap = argparse.ArgumentParser()
ap.add_argument("--stores", default="data/stores.csv")
ap.add_argument("--matches", default="data/matches/matches.csv.gz")
ap.add_argument("--stores-only", action="store_true")
args = ap.parse_args()

conn = get_connection()
cur = conn.cursor()
try:
    # --- stores (tiny table) ---
    stores = pd.read_csv(args.stores)
    stores["store_id"] = stores["store_id"].astype(str)
    rows = stores[["store_id", "name", "lat", "lon"]].astype(object).values.tolist()
    cur.execute("CREATE OR REPLACE TABLE stores (store_id STRING, name STRING, lat FLOAT, lon FLOAT)")
    cur.executemany("INSERT INTO stores VALUES (%s, %s, %s, %s)", rows)
    print(f"stores loaded: {len(rows)}")

    # --- matches (the Sedona output) ---
    if not args.stores_only:
        cur.execute("CREATE OR REPLACE TABLE ping_store_matches "
                    "(device_id STRING, store_id STRING, ts_local TIMESTAMP_NTZ)")
        cur.execute("CREATE OR REPLACE STAGE matches_stage "
                    "FILE_FORMAT = (TYPE = CSV SKIP_HEADER = 1 COMPRESSION = GZIP)")
        path = Path(args.matches).resolve().as_posix()
        cur.execute(f"PUT 'file://{path}' @matches_stage AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
        cur.execute("COPY INTO ping_store_matches FROM @matches_stage")
        cur.execute("SELECT COUNT(*), COUNT(DISTINCT device_id) FROM ping_store_matches")
        print("matches loaded (rows, people):", cur.fetchone())
finally:
    cur.close()
    conn.close()
