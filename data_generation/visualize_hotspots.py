
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Load hotspot analysis results
df = pd.read_csv("data/processed/hotspot_analysis.csv")

# Create output folder
output_path = Path("data/processed/visualizations")
output_path.mkdir(parents=True, exist_ok=True)

# Create readable cluster labels
df["Cluster_Label"] = df["Cluster"].apply(
    lambda x: f"Cluster {int(x)}"
)


# 1. GPS observations per cluster
fig, ax = plt.subplots(figsize=(9, 5))

bars = ax.bar(
    df["Cluster_Label"],
    df["GPS_Points"]
)

ax.bar_label(bars, padding=3)

ax.set_title("GPS Observations per Cluster")
ax.set_xlabel("DBSCAN Clusters")
ax.set_ylabel("Number of GPS Points")

plt.tight_layout()
plt.savefig(output_path / "cluster_gps_points.png")
plt.show()


# 2. Percentage distribution
fig, ax = plt.subplots(figsize=(9, 5))

bars = ax.bar(
    df["Cluster_Label"],
    df["Percentage_of_Total"]
)

ax.bar_label(
    bars,
    labels=[f"{x:.2f}%" for x in df["Percentage_of_Total"]],
    padding=3
)

ax.set_title("GPS Observation Distribution by Cluster")
ax.set_xlabel("DBSCAN Clusters")
ax.set_ylabel("Percentage of Total GPS Points (%)")

plt.tight_layout()
plt.savefig(output_path / "cluster_percentage.png")
plt.show()


# 3. Hotspot ranking
fig, ax = plt.subplots(figsize=(9, 5))

bars = ax.barh(
    df["Cluster_Label"],
    df["GPS_Points"]
)

ax.bar_label(bars, padding=3)

ax.set_title("Geographical Hotspot Ranking")
ax.set_xlabel("Number of GPS Points")
ax.set_ylabel("Hotspot")

ax.invert_yaxis()

plt.tight_layout()
plt.savefig(output_path / "hotspot_ranking.png")
plt.show()


print("HOTSPOT VISUALIZATIONS")
print("=" * 40)

print("Total clusters:", len(df))
print("Largest hotspot:", df.iloc[0]["Cluster_Label"])
print("GPS points:", df.iloc[0]["GPS_Points"])

print("\nAll charts saved successfully!")
print("Output folder:", output_path)
