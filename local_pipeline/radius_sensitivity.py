"""Radius sensitivity: how does the cannibalization result change with the catchment radius?
Re-runs the morning (06-09h) overlap between candidate store B and each existing store for several radii.
Usage: python local_pipeline\radius_sensitivity.py data_mock output_mock
Writes output_mock/radius_sensitivity.csv and prints a table."""
import sys, pathlib
import numpy as np, pandas as pd

RADII_M = [300, 500, 1000]
MORNING_HOURS = [6, 7, 8]
R = 6371000.0

def haversine(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi, dl = p2 - p1, np.radians(lon2 - lon1)
    h = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(h))

def main(data="data_mock", out="output_mock"):
    pings = pd.read_csv(f"{data}/pings.csv.gz", parse_dates=["ping_ts"])
    stores = pd.read_csv(f"{data}/stores.csv")
    morning = pings[pings.ping_ts.dt.hour.isin(MORNING_HOURS)]
    dist = {s.store_id: haversine(morning.lat.values, morning.lon.values, s.lat, s.lon)
            for s in stores.itertuples()}
    cand = stores[stores.status == "candidate"].store_id.iloc[0]
    rows = []
    for radius in RADII_M:
        seen = {sid: set(morning.device_id.values[d <= radius]) for sid, d in dist.items()}
        for e in stores[stores.status == "existing"].store_id:
            a, b = seen[e], seen[cand]
            rows.append(dict(radius_m=radius, candidate=cand, existing=e,
                             existing_morning_devices=len(a), shared_devices=len(a & b),
                             pct_intercepted=round(100 * len(a & b) / max(len(a), 1), 1)))
    res = pd.DataFrame(rows)
    out = pathlib.Path(out); out.mkdir(exist_ok=True)
    res.to_csv(out / "radius_sensitivity.csv", index=False)
    print(res.pivot(index="existing", columns="radius_m", values="pct_intercepted")
          .add_prefix("r=").add_suffix(" m").to_string())

if __name__ == "__main__":
    main(*sys.argv[1:3])
