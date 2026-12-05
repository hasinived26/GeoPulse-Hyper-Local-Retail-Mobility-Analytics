"""Pick N busy, well-separated places to act as extra stores (for the scale test).

Usage (repo root, main venv):  python spatial/make_many_stores.py --n 50 --min-sep 400
Writes data/stores_many.csv
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ingestion.common import PROCESSED_DIR, haversine_m

ap = argparse.ArgumentParser()
ap.add_argument("--n", type=int, default=50)
ap.add_argument("--min-sep", type=float, default=400, help="minimum metres between stores")
args = ap.parse_args()

counts = Counter()
for f in sorted(PROCESSED_DIR.glob("*.csv.gz")):          # one file = one person
    df = pd.read_csv(f, usecols=["lat", "lon"])
    counts.update(set(zip(df["lat"].round(3), df["lon"].round(3))))

picked = []
for (lat, lon), _people in counts.most_common(20000):
    if all(haversine_m(lat, lon, p[0], p[1]) >= args.min_sep for p in picked):
        picked.append((lat, lon))
    if len(picked) == args.n:
        break

rows = [(f"S{i + 1:03d}", f"Store {i + 1}", lat, lon) for i, (lat, lon) in enumerate(picked)]
pd.DataFrame(rows, columns=["store_id", "name", "lat", "lon"]).to_csv("data/stores_many.csv", index=False)
print(f"Wrote data/stores_many.csv with {len(rows)} stores")
