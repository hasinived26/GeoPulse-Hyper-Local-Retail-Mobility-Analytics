
import pandas as pd
from pathlib import Path

# Project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Dataset paths
SAMPLE_PATH = PROJECT_ROOT / "data/samples/gps_sample.csv"
CLEANED_PATH = PROJECT_ROOT / "data/processed/gps_cleaned.csv"
CLUSTER_PATH = PROJECT_ROOT / "data/processed/spatial/gps_clusters.csv"


# Test 1: Check whether input dataset exists
def test_sample_dataset_exists():
    assert SAMPLE_PATH.exists()


# Test 2: Check whether cleaned dataset exists
def test_cleaned_dataset_exists():
    assert CLEANED_PATH.exists()


# Test 3: Check required columns
def test_cleaned_dataset_columns():
    df = pd.read_csv(CLEANED_PATH)

    required_columns = [
        "DeviceID",
        "TrajectoryID",
        "Latitude",
        "Longitude",
        "Timestamp",
        "Speed_kmh",
        "Is_Anomaly",
        "Record_Status"
    ]

    for column in required_columns:
        assert column in df.columns


# Test 4: Check missing values in original GPS fields
def test_no_missing_gps_values():
    df = pd.read_csv(CLEANED_PATH)

    gps_columns = [
        "DeviceID",
        "TrajectoryID",
        "Latitude",
        "Longitude",
        "Altitude",
        "Timestamp"
    ]

    assert not df[gps_columns].isnull().any().any()


# Test 5: Check valid latitude values
def test_valid_latitude():
    df = pd.read_csv(CLEANED_PATH)

    assert df["Latitude"].between(-90, 90).all()


# Test 6: Check valid longitude values
def test_valid_longitude():
    df = pd.read_csv(CLEANED_PATH)

    assert df["Longitude"].between(-180, 180).all()


# Test 7: Check duplicate records
def test_no_duplicate_records():
    df = pd.read_csv(CLEANED_PATH)

    assert df.duplicated().sum() == 0


# Test 8: Check DBSCAN output
def test_cluster_dataset_exists():
    assert CLUSTER_PATH.exists()


# Test 9: Check cluster labels
def test_cluster_labels():
    df = pd.read_csv(CLUSTER_PATH)

    assert "Cluster" in df.columns
    assert df["Cluster"].notna().all()


# Test 10: Check suspicious record flags
def test_anomaly_flags():
    df = pd.read_csv(CLEANED_PATH)

    assert df["Is_Anomaly"].notna().all()

    valid_statuses = [
        "Normal",
        "Suspicious",
        "Insufficient Data"
    ]

    assert df["Record_Status"].isin(valid_statuses).all()
