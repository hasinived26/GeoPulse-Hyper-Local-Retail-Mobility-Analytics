
import pandas as pd
from pathlib import Path

# Load DBSCAN clustered dataset
df = pd.read_csv("data/processed/gps_clusters.csv")

# Convert timestamp
df["Timestamp"] = pd.to_datetime(df["Timestamp"])

# Exclude noise points
df = df[df["Cluster"] != -1].copy()

# Extract date and time information
df["Date"] = df["Timestamp"].dt.date
df["Hour"] = df["Timestamp"].dt.hour
df["Day_of_Week"] = df["Timestamp"].dt.day_name()

# 1. Overall hourly activity
hourly_activity = (
    df.groupby("Hour")
    .size()
    .reset_index(name="GPS_Points")
    .sort_values("Hour")
)

# 2. Activity by day of the week
weekday_order = [
    "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday", "Sunday"
]

weekday_activity = (
    df.groupby("Day_of_Week")
    .size()
    .reindex(weekday_order, fill_value=0)
    .reset_index(name="GPS_Points")
)

# 3. Hourly activity for each geographical cluster
cluster_hourly_activity = (
    df.groupby(["Cluster", "Hour"])
    .size()
    .reset_index(name="GPS_Points")
)

# Save results
output_dir = Path("data/processed")
output_dir.mkdir(parents=True, exist_ok=True)

hourly_activity.to_csv(
    output_dir / "hourly_activity.csv",
    index=False
)

weekday_activity.to_csv(
    output_dir / "weekday_activity.csv",
    index=False
)

cluster_hourly_activity.to_csv(
    output_dir / "cluster_hourly_activity.csv",
    index=False
)

# Display results
print("TEMPORAL GPS ACTIVITY ANALYSIS")
print("=" * 45)

print("\nTotal GPS records analysed:", len(df))

print("\n1. Hourly GPS activity:")
print(hourly_activity.to_string(index=False))

print("\n2. Day-wise GPS activity:")
print(weekday_activity.to_string(index=False))

print("\n3. Cluster-wise hourly activity:")
print(cluster_hourly_activity.to_string(index=False))

print("\nAnalysis completed successfully!")

print("\nOutput files:")
print("1. hourly_activity.csv")
print("2. weekday_activity.csv")
print("3. cluster_hourly_activity.csv")
