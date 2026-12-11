"""Unit tests for the local GeoPulse pipeline. Run from the project root: python -m pytest tests -q"""
import numpy as np, pandas as pd
from local_pipeline.local_pipeline import haversine, main

A = (12.9716, 77.5946)   # existing store A
B = (12.9775, 77.6000)   # candidate store B, about 880 m from A
FAR = (13.2000, 77.9000) # far from every store

def test_haversine_one_degree_latitude_is_about_111_km():
    d = haversine(np.array([0.0]), np.array([0.0]), 1.0, 0.0)[0]
    assert abs(d - 111195) < 500

def test_haversine_same_point_is_zero():
    assert haversine(np.array([A[0]]), np.array([A[1]]), A[0], A[1])[0] < 1e-6

def _write(tmp_path, rows):
    stores = pd.DataFrame([("A", "Store A", *A, "existing"), ("B", "Store B", *B, "candidate")],
                          columns=["store_id", "store_name", "lat", "lon", "status"])
    stores.to_csv(tmp_path / "stores.csv", index=False)
    pd.DataFrame(rows, columns=["device_id", "lat", "lon", "ping_ts"]).to_csv(tmp_path / "pings.csv.gz", index=False)

def test_overlap_and_footfall_on_known_data(tmp_path):
    # d1 only at A, d2 at A and B, d3 only at B (all in the morning), d4 far away
    rows = [("d1", *A, "2026-11-02 07:00:00"),
            ("d2", *A, "2026-11-02 07:10:00"), ("d2", *B, "2026-11-02 07:30:00"),
            ("d3", *B, "2026-11-02 07:40:00"),
            ("d4", *FAR, "2026-11-02 07:50:00")]
    _write(tmp_path, rows)
    out = tmp_path / "out"
    main(str(tmp_path), str(out))
    over = pd.read_csv(out / "cannibalization.csv")
    row = over[(over.candidate == "B") & (over.existing == "A")].iloc[0]
    assert row.existing_morning_devices == 2       # d1, d2
    assert row.shared_devices == 1                 # d2
    assert row.pct_of_existing_morning_traffic_intercepted == 50.0
    ff = pd.read_csv(out / "footfall_hourly.csv")
    a7 = ff[(ff.store_id == "A") & (ff.hour_of_day == 7)].iloc[0]
    assert a7.unique_visitors == 2                 # distinct devices, not pings

def test_pings_outside_radius_are_not_counted(tmp_path):
    rows = [("d1", *FAR, "2026-11-02 07:00:00"), ("d2", *A, "2026-11-02 07:05:00")]
    _write(tmp_path, rows)
    out = tmp_path / "out"
    main(str(tmp_path), str(out))
    ff = pd.read_csv(out / "footfall_hourly.csv")
    assert set(ff.store_id) == {"A"}
    assert ff.unique_visitors.sum() == 1
