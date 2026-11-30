
import pandas as pd
import numpy as np
from sklearn.cluster import DBSCAN
from pathlib import Path

# Load cleaned GPS dataset
df = pd.read_csv("data/processed/gps_cleaned.csv")

# Remove suspicious records
df = df[df["Is_Anomaly"] == False].copy()

# Remove missing coordinates
df = df.dropna(subset=["Latitude", "Longitude"])

# Convert latitude and longitude to radians
coordinates = np.radians(
    df[["Latitude", "Longitude"]].values
)

# DBSCAN parameters
earth_radius = 6371000  # metres
eps_distance = 100     # 100 metres
min_samples = 10

# Convert distance into radians
eps_radians = eps_distance / earth_radius

# Apply DBSCAN
dbscan = DBSCAN(
    eps=eps_radians,
    min_samples=min_samples,
    metric="haversine",
    algorithm="ball_tree"
)

df["Cluster"] = dbscan.fit_predict(coordinates)

# Separate clusters and noise
clusters = df[df["Cluster"] != -1]
noise = df[df["Cluster"] == -1]

# Generate cluster summary
cluster_summary = clusters.groupby("Cluster").agg(
    GPS_Points=("Latitude", "count"),
    Center_Latitude=("Latitude", "mean"),
    Center_Longitude=("Longitude", "mean")
).reset_index()

# Save results
output_dir = Path("data/processed")
output_dir.mkdir(parents=True, exist_ok=True)

df.to_csv(
    output_dir / "gps_clusters.csv",
    index=False
)

cluster_summary.to_csv(
    output_dir / "cluster_summary.csv",
    index=False
)

# Display results
print("DBSCAN CLUSTERING RESULTS")
print("=" * 40)

print("Total GPS points analysed:", len(df))

print("Number of clusters:",
      df["Cluster"].nunique() - (1 if -1 in df["Cluster"].values else 0))

print("Noise points:", len(noise))

print("\nCluster-wise GPS point count:")
print(cluster_summary.to_string(index=False))

print("\nCluster summary saved successfully!")
print("Output files:")
print("1. data/processed/gps_clusters.csv")
print("2. data/processed/cluster_summary.csv")
