import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from pathlib import Path
from getpass import getpass

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
INPUT_FILE = PROJECT_ROOT / "data" / "processed" / "gps_cleaned.csv"

# Database configuration
DB_CONFIG = {
    "host": "localhost",
    "database": "geopulse_db",
    "user": "postgres",
    "port": 5432
}


def load_data():
    """Read cleaned GPS data."""
    df = pd.read_csv(
        INPUT_FILE,
        dtype={
            "DeviceID": str,
            "TrajectoryID": str
        }
    )

    df["Timestamp"] = pd.to_datetime(df["Timestamp"])

    df["Is_Anomaly"] = df["Is_Anomaly"].fillna(False).astype(bool)

    print(f"Loaded {len(df)} GPS records from CSV.")
    return df


def load_to_database(df, password):
    """Insert devices, trajectories and GPS points."""

    connection = psycopg2.connect(
        **DB_CONFIG,
        password=password
    )

    try:
        cursor = connection.cursor()

        # 1. Insert unique devices
        devices = [
            (device_id,)
            for device_id in df["DeviceID"].dropna().unique()
        ]

        execute_values(
            cursor,
            """
            INSERT INTO devices (device_id)
            VALUES %s
            ON CONFLICT (device_id) DO NOTHING
            """,
            devices
        )

        print("Devices inserted or already present.")

        # 2. Insert unique trajectories
        trajectories = (
            df[["TrajectoryID", "DeviceID"]]
            .drop_duplicates()
            .dropna()
        )

        trajectory_records = [
            (row.TrajectoryID, row.DeviceID)
            for row in trajectories.itertuples(index=False)
        ]

        execute_values(
            cursor,
            """
            INSERT INTO trajectories (trajectory_id, device_id)
            VALUES %s
            ON CONFLICT (trajectory_id) DO NOTHING
            """,
            trajectory_records
        )

        print("Trajectories inserted or already present.")

        # 3. Prepare GPS records
        gps_records = []

        for row in df.itertuples(index=False):
            gps_records.append((
                row.TrajectoryID,
                row.Latitude,
                row.Longitude,
                row.Altitude,
                row.Timestamp,
                None if pd.isna(row.Distance_km) else row.Distance_km,
                None if pd.isna(row.Time_Difference) else row.Time_Difference,
                None if pd.isna(row.Speed_kmh) else row.Speed_kmh,
                bool(row.Is_Anomaly),
                row.Record_Status,
                row.Longitude,
                row.Latitude
            ))

        # 4. Insert GPS points with PostGIS geometry
        execute_values(
            cursor,
            """
            INSERT INTO gps_points (
                trajectory_id,
                latitude,
                longitude,
                altitude_ft,
                recorded_at,
                distance_km,
                time_difference_seconds,
                speed_kmh,
                is_anomaly,
                record_status,
                geom
            )
            VALUES %s
            ON CONFLICT (trajectory_id, recorded_at) DO NOTHING
            """,
            gps_records,
            template="""
            (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                ST_SetSRID(
                    ST_MakePoint(%s, %s),
                    4326
                )::geography
            )
            """
        )

        connection.commit()

        cursor.execute("SELECT COUNT(*) FROM devices")
        print("Total devices:", cursor.fetchone()[0])

        cursor.execute("SELECT COUNT(*) FROM trajectories")
        print("Total trajectories:", cursor.fetchone()[0])

        cursor.execute("SELECT COUNT(*) FROM gps_points")
        print("Total GPS points:", cursor.fetchone()[0])

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    print("Starting GeoPulse PostgreSQL ETL...")

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

    df = load_data()

    password = getpass("Enter PostgreSQL password: ")

    load_to_database(df, password)

    print("GeoPulse ETL completed successfully!")
