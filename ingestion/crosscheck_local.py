"""Count dots and distinct people within RADIUS_M of each store,
for all hours and for the morning window, plus the A/B overlap.
Reads one user file at a time, so it works with all 182 users."""
import pandas as pd
from pathlib import Path

from common import PROCESSED_DIR, haversine_m

RADIUS_M = 500
MORNING = (7, 10)   # local hours: from 07:00 up to (not including) 10:00

PROJECT_ROOT = Path(__file__).resolve().parent.parent
stores = pd.read_csv(PROJECT_ROOT / "data" / "stores.csv")

# people[(store, window)] = set of device_ids; dots[...] = number of pings
people = {(s, w): set() for s in stores["store_id"] for w in ("all", "morning")}
dots = {key: 0 for key in people}

for f in sorted(PROCESSED_DIR.glob("*.csv.gz")):
    df = pd.read_csv(f, dtype={"device_id": str}, parse_dates=["ts_local"])
    if df.empty:
        continue
    hour = df["ts_local"].dt.hour
    is_morning = ((hour >= MORNING[0]) & (hour < MORNING[1])).to_numpy()
    lat, lon = df["lat"].to_numpy(), df["lon"].to_numpy()

    for s in stores.itertuples():
        inside = haversine_m(lat, lon, s.lat, s.lon) <= RADIUS_M
        for window, mask in (("all", inside), ("morning", inside & is_morning)):
            people[(s.store_id, window)] |= set(df.loc[mask, "device_id"])
            dots[(s.store_id, window)] += int(mask.sum())

for (store, window), p in people.items():
    print(f"Store {store} [{window:>7}]: {dots[(store, window)]:>9,} dots, {len(p):>4} people")

print()
for window in ("all", "morning"):
    a, b = people[("A", window)], people[("B", window)]
    both = a & b
    pct = 100 * len(both) / len(a) if a else float("nan")
    print(f"[{window:>7}] people at BOTH A and B: {len(both)} = {pct:.1f}% of Store A's people")
