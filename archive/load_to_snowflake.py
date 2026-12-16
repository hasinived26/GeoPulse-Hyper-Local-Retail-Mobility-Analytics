"""Uploaded  data/processed/*.csv.gz to Snowflake and build raw.pings."""
import os
from pathlib import Path
import snowflake.connector
from dotenv import load_dotenv

project_root = Path(__file__).resolve().parents[1]
load_dotenv(project_root / ".env")

files = sorted((project_root / "data" / "processed").glob("*.csv.gz"))
if not files:
    raise FileNotFoundError(
        f"No input CSV files found in {project_root / 'data' / 'processed'}"
    )

required_settings = ("SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD")
missing_settings = [name for name in required_settings if not os.environ.get(name)]
if missing_settings:
    raise RuntimeError(
        "Missing Snowflake settings: "
        + ", ".join(missing_settings)
        + ". Set them in the project .env file or environment."
    )

conn = snowflake.connector.connect(
    account=os.environ["SNOWFLAKE_ACCOUNT"],
    user=os.environ["SNOWFLAKE_USER"],
    password=os.environ["SNOWFLAKE_PASSWORD"],
    warehouse="GEOPULSE_WH",
    database="GEOPULSE",
    schema="RAW",
)
cur = conn.cursor()

try:
    cur.execute("TRUNCATE TABLE pings_load")
    cur.execute("REMOVE @pings_stage")

    for f in files:
        path = f.resolve().as_posix()
        cur.execute(f"PUT 'file://{path}' @pings_stage AUTO_COMPRESS=FALSE OVERWRITE=TRUE")
        print("uploaded", f.name)

    cur.execute("COPY INTO pings_load FROM @pings_stage")

    # NOTE: ST_MAKEPOINT takes LONGITUDE first, then latitude.
    cur.execute("""
        CREATE OR REPLACE TABLE pings AS
        SELECT device_id, lat, lon, ts_local, ST_MAKEPOINT(lon, lat) AS geog
        FROM pings_load
    """)

    cur.execute("SELECT COUNT(*), COUNT(DISTINCT device_id) FROM pings")
    print("rows, devices in Snowflake:", cur.fetchone())
finally:
    cur.close()
    conn.close()