import pandas as pd
import numpy as np
from sklearn.cluster import DBSCAN
from pathlib import Path
from config_loader import get_config
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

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
earth_radius = get_config("clustering", "earth_radius")
eps_distance = get_config("clustering", "eps_distance")
min_samples = get_config("clustering", "min_samples")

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
df.to_csv(
    PROJECT_ROOT / get_config("paths", "clustered_data"),
    index=False
)

cluster_summary.to_csv(
    PROJECT_ROOT / get_config("paths", "cluster_summary"),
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
