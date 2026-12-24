"""The local steps of the daily GeoPulse pipeline.
Every step is a small function that raises StepError when something is wrong, so a
scheduler (Airflow, Windows Task Scheduler, or run_pipeline.py) can tell success from failure.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ingestion import clean_and_export as _clean  # noqa: E402  (constants only, no side effects)
from ingestion.common import haversine_m  # noqa: E402

RAW_DIR = ROOT / _clean.RAW_DIR
PROCESSED_DIR = ROOT / "data" / "processed"
MATCHES_FILE = ROOT / "data" / "matches" / "matches.csv.gz"
STORES_FILE = ROOT / "data" / "stores.csv"
HANDOFF_DIR = ROOT / "data" / "handoff"
RADIUS_M = 500


class StepError(RuntimeError):
    """A step found a problem. The message says what to fix."""


def _run(cmd, log):
    log("$ " + " ".join(str(c) for c in cmd))
    proc = subprocess.run([str(c) for c in cmd], cwd=ROOT, capture_output=True, text=True)
    for line in (proc.stdout + proc.stderr).strip().splitlines()[-25:]:
        log("  " + line)
    if proc.returncode != 0:
        raise StepError(f"command failed with exit code {proc.returncode}: {' '.join(str(c) for c in cmd)}")


def _read_stores() -> pd.DataFrame:
    if not STORES_FILE.exists():
        raise StepError(f"{STORES_FILE} not found. Run ingestion/pick_stores.py --save")
    stores = pd.read_csv(STORES_FILE, dtype={"store_id": str})
    missing = {"store_id", "name", "lat", "lon"} - set(stores.columns)
    if missing:
        raise StepError(f"stores.csv is missing columns: {sorted(missing)}")
    return stores


# steps
def check_inputs(log=print, need_java: bool = True) -> dict:

    problems = []
    if not RAW_DIR.is_dir() or not any(RAW_DIR.glob("*/Trajectory/*.plt")):
        problems.append(f"GeoLife files not found under {RAW_DIR}")

    try:
        stores = _read_stores()
        if stores["store_id"].duplicated().any():
            problems.append("stores.csv has duplicate store_id values")
        bad = stores[~(stores["lat"].between(_clean.LAT_MIN, _clean.LAT_MAX)
                       & stores["lon"].between(_clean.LON_MIN, _clean.LON_MAX))]
        if len(bad):
            problems.append("stores outside the Beijing box (lat/lon swapped?): " + ", ".join(bad["store_id"]))
    except StepError as e:
        problems.append(str(e))

    if need_java and shutil.which("java") is None:
        problems.append("Java not found on PATH (Sedona needs Java 11)")

    if problems:
        raise StepError("; ".join(problems))
    log("inputs look fine")
    return {"stores": int(len(stores))}


def clean(log=print, users: int = 182) -> dict:
    # Rebuild data/processed from the raw files (old files are removed first).
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for old in PROCESSED_DIR.glob("*.csv.gz"):
        old.unlink()
    _run([sys.executable, "ingestion/clean_and_export.py", "--users", users], log)
    n = len(list(PROCESSED_DIR.glob("*.csv.gz")))
    if n == 0:
        raise StepError("clean_and_export.py produced no files")
    return {"files": n}


def validate_clean(log=print) -> dict:
    # Sanity checks on the cleaned data, including the time zone.
    files = sorted(PROCESSED_DIR.glob("*.csv.gz"))
    if not files:
        raise StepError("no files in data/processed")
    hours = [0] * 24
    rows = 0
    for f in files:
        df = pd.read_csv(f, usecols=["ts_local"], parse_dates=["ts_local"])
        if df.empty:
            continue
        rows += len(df)
        for h, c in df["ts_local"].dt.hour.value_counts().items():
            hours[int(h)] += int(c)
    if rows == 0:
        raise StepError("processed files contain no rows")
    quietest = min(range(24), key=lambda h: hours[h])
    busiest = max(range(24), key=lambda h: hours[h])
    if not 0 <= quietest <= 6:
        raise StepError(f"quietest hour is {quietest:02d}:00 (expected between 00:00 and 06:59). "
                        "The time zone offset in clean_and_export.py is probably wrong.")
    log(f"{len(files)} files, {rows:,} rows, quietest hour {quietest:02d}:00, busiest {busiest:02d}:00")
    return {"files": len(files), "rows": rows, "quietest_hour": quietest, "busiest_hour": busiest}


def spatial_join(log=print, memory: str = "4g") -> dict:
    # Run the Sedona spatial join (writes data/matches/matches.csv.gz).
    if MATCHES_FILE.exists():
        MATCHES_FILE.unlink()
    _run([sys.executable, "spatial/spatial_join.py", "--memory", memory], log)
    if not MATCHES_FILE.exists():
        raise StepError("Sedona finished but data/matches/matches.csv.gz was not written")
    return {"matches_file_mb": round(MATCHES_FILE.stat().st_size / 1e6, 2)}


def _pandas_counts(stores: pd.DataFrame, radius_m: float):
    dots = {sid: 0 for sid in stores["store_id"]}
    people = {sid: set() for sid in stores["store_id"]}
    for f in sorted(PROCESSED_DIR.glob("*.csv.gz")):
        df = pd.read_csv(f, usecols=["device_id", "lat", "lon"], dtype={"device_id": str})
        if df.empty:
            continue
        lat, lon = df["lat"].to_numpy(), df["lon"].to_numpy()
        for s in stores.itertuples():
            inside = haversine_m(lat, lon, s.lat, s.lon) <= radius_m
            n = int(inside.sum())
            if n:
                dots[s.store_id] += n
                people[s.store_id].update(df.loc[inside, "device_id"].unique())
    return dots, {k: len(v) for k, v in people.items()}


def validate_matches(log=print, min_people: int = 10, dots_tolerance: float = 0.02, people_tolerance: int = 2) -> dict:
    # The matches file must be sane AND agree with an independent pandas calculation.
    if not MATCHES_FILE.exists():
        raise StepError("matches.csv.gz not found")
    stores = _read_stores()
    m = pd.read_csv(MATCHES_FILE, dtype={"device_id": str, "store_id": str})
    if m.empty:
        raise StepError("matches file is empty")
    if not {"device_id", "store_id", "ts_local"} <= set(m.columns):
        raise StepError("matches file has the wrong columns")

    sed_dots = m.groupby("store_id").size().to_dict()
    sed_people = m.groupby("store_id")["device_id"].nunique().to_dict()
    pd_dots, pd_people = _pandas_counts(stores, RADIUS_M)

    problems, result = [], {}
    for sid in stores["store_id"]:
        sd, sp = int(sed_dots.get(sid, 0)), int(sed_people.get(sid, 0))
        pdd, pp = pd_dots[sid], pd_people[sid]
        result[sid] = {"sedona_dots": sd, "pandas_dots": pdd, "sedona_people": sp, "pandas_people": pp}
        log(f"store {sid}: dots sedona {sd:,} vs pandas {pdd:,} | people sedona {sp} vs pandas {pp}")
        if sp < min_people:
            problems.append(f"store {sid} has only {sp} people (minimum {min_people})")
        if abs(sd - pdd) > dots_tolerance * max(pdd, 1):
            problems.append(f"store {sid}: dots differ by more than {dots_tolerance:.0%} ({sd} vs {pdd})")
        if abs(sp - pp) > people_tolerance:
            problems.append(f"store {sid}: people differ by more than {people_tolerance} ({sp} vs {pp})")
    if problems:
        raise StepError("; ".join(problems))
    return result


def package_handoff(log=print) -> dict:
    # Copy the verified matches file to data/handoff/ with a small report, ready to upload.
    if not MATCHES_FILE.exists():
        raise StepError("matches.csv.gz not found")
    latest = HANDOFF_DIR / "latest"
    latest.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d")
    shutil.copy2(MATCHES_FILE, latest / "matches.csv.gz")
    shutil.copy2(MATCHES_FILE, HANDOFF_DIR / f"matches_{stamp}.csv.gz")
    sha = hashlib.sha256(MATCHES_FILE.read_bytes()).hexdigest()
    rows = len(pd.read_csv(MATCHES_FILE, usecols=["device_id"]))
    report = {"generated_at": datetime.now().isoformat(timespec="seconds"), "rows": rows, "sha256": sha}
    (latest / "report.json").write_text(json.dumps(report, indent=2))
    log(f"ready to upload: {latest / 'matches.csv.gz'} ({rows:,} rows)")
    return report
