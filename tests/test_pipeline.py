"""Tests for the pipeline steps and the runner. They use tiny made-up data, so no Spark or Snowflake is needed."""
import json

import numpy as np
import pandas as pd
import pytest

from ingestion.common import haversine_m
from pipeline import run_pipeline, steps

STORES = pd.DataFrame({"store_id": ["A", "B"], "name": ["Store A", "Store B"],
                       "lat": [39.975, 39.982], "lon": [116.331, 116.327]})


@pytest.fixture()
def world(tmp_path, monkeypatch):
    """Point every path in steps.py at a temporary folder."""
    monkeypatch.setattr(steps, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(steps, "PROCESSED_DIR", tmp_path / "processed")
    monkeypatch.setattr(steps, "MATCHES_FILE", tmp_path / "matches" / "matches.csv.gz")
    monkeypatch.setattr(steps, "STORES_FILE", tmp_path / "stores.csv")
    monkeypatch.setattr(steps, "HANDOFF_DIR", tmp_path / "handoff")
    monkeypatch.setattr(run_pipeline, "LOG_DIR", tmp_path / "logs")
    (tmp_path / "processed").mkdir()
    (tmp_path / "matches").mkdir()
    STORES.to_csv(tmp_path / "stores.csv", index=False)
    return tmp_path


def make_processed(root, quiet_hours=(3, 4), devices=15, seed=1):
    """15 people, a few pings every hour near the stores, fewest in the quiet hours."""
    rng = np.random.default_rng(seed)
    for d in range(devices):
        rows = []
        for h in range(24):
            n = 1 if h in quiet_hours else 6
            for _ in range(n):
                s = STORES.iloc[rng.integers(0, 2)]
                rows.append({"device_id": f"{d:03d}",
                             "lat": s.lat + rng.normal(0, 0.0012), "lon": s.lon + rng.normal(0, 0.0012),
                             "ts_local": pd.Timestamp("2008-10-23") + pd.Timedelta(hours=h, minutes=int(rng.integers(0, 59)))})
        pd.DataFrame(rows).to_csv(root / "processed" / f"{d:03d}.csv.gz", index=False)


def make_matches(root, keep=1.0):
    """What a correct spatial join would output, computed independently with haversine."""
    parts = []
    for f in sorted((root / "processed").glob("*.csv.gz")):
        df = pd.read_csv(f, dtype={"device_id": str})
        for s in STORES.itertuples():
            inside = df[haversine_m(df.lat.to_numpy(), df.lon.to_numpy(), s.lat, s.lon) <= 500]
            parts.append(pd.DataFrame({"device_id": inside.device_id, "store_id": s.store_id, "ts_local": inside.ts_local}))
    m = pd.concat(parts, ignore_index=True)
    if keep < 1.0:
        m = m.sample(frac=keep, random_state=0)
    m.to_csv(root / "matches" / "matches.csv.gz", index=False)
    return m


# basics
def test_haversine_matches_known_distance():
    d = float(haversine_m(39.975, 116.331, 39.982, 116.327))
    assert 840 < d < 860


# check_inputs
def test_check_inputs_ok(world):
    (world / "raw" / "000" / "Trajectory").mkdir(parents=True)
    (world / "raw" / "000" / "Trajectory" / "a.plt").write_text("x")
    assert steps.check_inputs(print, need_java=False) == {"stores": 2}


def test_check_inputs_reports_every_problem(world):
    pd.DataFrame({"store_id": ["A"], "name": ["x"], "lat": [116.3], "lon": [39.9]}).to_csv(world / "stores.csv", index=False)
    with pytest.raises(steps.StepError) as e:
        steps.check_inputs(print, need_java=False)
    msg = str(e.value)
    assert "GeoLife files not found" in msg and "outside the Beijing box" in msg


# validate_clean
def test_validate_clean_passes_with_correct_time_zone(world):
    make_processed(world)
    out = steps.validate_clean(print)
    assert out["quietest_hour"] in (3, 4) and out["files"] == 15


def test_validate_clean_catches_wrong_time_zone(world):
    make_processed(world, quiet_hours=(12, 13))
    with pytest.raises(steps.StepError, match="time zone"):
        steps.validate_clean(print)


def test_validate_clean_needs_files(world):
    with pytest.raises(steps.StepError):
        steps.validate_clean(print)


# validate_matches
def test_validate_matches_passes_when_results_agree(world):
    make_processed(world)
    make_matches(world)
    out = steps.validate_matches(print, min_people=5)
    assert out["A"]["sedona_dots"] == out["A"]["pandas_dots"] > 0


def test_validate_matches_catches_missing_rows(world):
    make_processed(world)
    make_matches(world, keep=0.6)
    with pytest.raises(steps.StepError, match="dots differ"):
        steps.validate_matches(print, min_people=1, people_tolerance=999)


def test_validate_matches_catches_too_few_people(world):
    make_processed(world, devices=3)
    make_matches(world)
    with pytest.raises(steps.StepError, match="only"):
        steps.validate_matches(print, min_people=10)


def test_validate_matches_catches_empty_file(world):
    make_processed(world)
    pd.DataFrame(columns=["device_id", "store_id", "ts_local"]).to_csv(world / "matches" / "matches.csv.gz", index=False)
    with pytest.raises(steps.StepError, match="empty"):
        steps.validate_matches(print)


# package_handoff
def test_package_handoff_writes_file_and_report(world):
    make_processed(world)
    m = make_matches(world)
    report = steps.package_handoff(print)
    saved = json.loads((world / "handoff" / "latest" / "report.json").read_text())
    assert saved["rows"] == len(m) == report["rows"]
    assert (world / "handoff" / "latest" / "matches.csv.gz").exists()


# the runner
def test_dry_run_prints_the_plan(capsys):
    assert run_pipeline.main(["--dry-run", "--skip", "clean", "spatial_join"]) == 0
    out = capsys.readouterr().out
    assert "check_inputs -> validate_clean -> validate_matches -> package_handoff" in out


def test_runner_success_writes_report(world):
    make_processed(world)
    assert run_pipeline.main(["--only", "validate_clean"]) == 0
    report = json.loads((world / "logs" / "last_run.json").read_text())
    assert report["ok"] and report["steps"][0]["metrics"]["files"] == 15


def test_runner_stops_at_first_failure_and_returns_1(world):
    make_processed(world, quiet_hours=(12, 13))
    code = run_pipeline.main(["--only", "validate_clean", "package_handoff", "--retries", "1", "--retry-wait", "0"])
    report = json.loads((world / "logs" / "last_run.json").read_text())
    assert code == 1 and not report["ok"]
    assert [s["step"] for s in report["steps"]] == ["validate_clean"]      # package_handoff never ran
    assert report["steps"][0]["attempts"] == 2                             # 1 try + 1 retry
