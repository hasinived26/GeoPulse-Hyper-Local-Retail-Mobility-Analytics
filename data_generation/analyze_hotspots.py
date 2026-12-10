import pandas as pd
from pathlib import Path
from pathlib import Path
from config_loader import get_config

PROJECT_ROOT = Path(__file__).resolve().parent.parent
# Load DBSCAN results
df = pd.read_csv(
    PROJECT_ROOT / get_config("paths", "clustered_data")
)

summary = pd.read_csv(
    PROJECT_ROOT / get_config("paths", "cluster_summary")
)
# Calculate total analysed points
total_points = len(df)

# Separate clustered points and noise
clustered_points = df[df["Cluster"] != -1]
noise_points = df[df["Cluster"] == -1]

total_clustered = len(clustered_points)
total_noise = len(noise_points)

# Calculate percentage of all GPS observations
summary["Percentage_of_Total"] = (
    summary["GPS_Points"] / total_points
) * 100

# Calculate percentage among clustered points only
summary["Percentage_of_Clusters"] = (
    summary["GPS_Points"] / total_clustered
) * 100

# Rank clusters by GPS point count
summary = summary.sort_values(
    "GPS_Points",
    ascending=False
).reset_index(drop=True)

summary["Hotspot_Rank"] = range(1, len(summary) + 1)

# Save hotspot analysis
output_path = PROJECT_ROOT / get_config(
    "paths", "hotspot_analysis"
)

output_path.parent.mkdir(parents=True, exist_ok=True)
summary.to_csv(output_path, index=False)

# Display results
print("GPS HOTSPOT ANALYSIS")
print("=" * 45)

print("Total GPS points:", total_points)
print("Clustered GPS points:", total_clustered)
print("Noise points:", total_noise)

print("\nHOTSPOT RANKING")
print(summary[
    [
        "Hotspot_Rank",
        "Cluster",
        "GPS_Points",
        "Percentage_of_Total",
        "Percentage_of_Clusters"
    ]
].to_string(index=False, formatters={
    "Percentage_of_Total": "{:.2f}%".format,
    "Percentage_of_Clusters": "{:.2f}%".format
}))

print("\nHighest activity cluster:")
print("Cluster ID:", summary.iloc[0]["Cluster"])
print("GPS points:", summary.iloc[0]["GPS_Points"])

print("\nSaved to:", output_path)
