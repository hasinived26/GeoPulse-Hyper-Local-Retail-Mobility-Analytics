"""Plot average unique visitors per hour of day for each store.
Usage: python plot_footfall.py output_mock   (folder that has footfall_hour_of_day_profile.csv)
Saves footfall_by_hour.png in that folder."""
import sys, pathlib
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

folder = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "output_mock")
df = pd.read_csv(folder / "footfall_hour_of_day_profile.csv", index_col="hour_of_day")
fig, ax = plt.subplots(figsize=(9, 4.5))
for store in df.columns:
    ax.plot(df.index, df[store], marker="o", label=f"Store {store}")
ax.set_xticks(range(0, 24, 2))
ax.set_xlabel("Hour of day"); ax.set_ylabel("Avg unique visitors in 500 m catchment")
ax.set_title("GeoPulse: hourly footfall by store"); ax.grid(alpha=.3); ax.legend()
fig.tight_layout(); fig.savefig(folder / "footfall_by_hour.png", dpi=150)
print("saved", folder / "footfall_by_hour.png")
