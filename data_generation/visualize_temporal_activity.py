import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Load temporal analysis results
hourly = pd.read_csv("data/processed/hourly_activity.csv")
weekday = pd.read_csv("data/processed/weekday_activity.csv")
cluster_hourly = pd.read_csv(
    "data/processed/cluster_hourly_activity.csv"
)

# Create output folder
output_path = Path("data/processed/visualizations")
output_path.mkdir(parents=True, exist_ok=True)


# 1. Hourly GPS activity
fig, ax = plt.subplots(figsize=(10, 5))

bars = ax.bar(
    hourly["Hour"],
    hourly["GPS_Points"]
)

ax.bar_label(bars, padding=3)

ax.set_title("GPS Activity by Hour of Day")
ax.set_xlabel("Hour of Day")
ax.set_ylabel("Number of GPS Observations")
ax.set_xticks(range(24))

plt.tight_layout()
plt.savefig(output_path / "hourly_activity.png")
plt.show()


# 2. Day-wise GPS activity
fig, ax = plt.subplots(figsize=(10, 5))

bars = ax.bar(
    weekday["Day_of_Week"],
    weekday["GPS_Points"]
)

ax.bar_label(bars, padding=3)

ax.set_title("GPS Activity by Day of Week")
ax.set_xlabel("Day of Week")
ax.set_ylabel("Number of GPS Observations")

plt.xticks(rotation=30)
plt.tight_layout()
plt.savefig(output_path / "weekday_activity.png")
plt.show()


# 3. Cluster-wise hourly activity heatmap
pivot_data = cluster_hourly.pivot(
    index="Cluster",
    columns="Hour",
    values="GPS_Points"
).fillna(0)

fig, ax = plt.subplots(figsize=(12, 5))

image = ax.imshow(
    pivot_data.values,
    aspect="auto",
    cmap="YlOrRd"
)

ax.set_title("Hourly Activity Across Geographical Clusters")
ax.set_xlabel("Hour of Day")
ax.set_ylabel("Cluster ID")

ax.set_xticks(range(len(pivot_data.columns)))
ax.set_xticklabels(pivot_data.columns)

ax.set_yticks(range(len(pivot_data.index)))
ax.set_yticklabels(pivot_data.index)

fig.colorbar(
    image,
    ax=ax,
    label="Number of GPS Observations"
)

plt.tight_layout()
plt.savefig(output_path / "cluster_hourly_heatmap.png")
plt.show()


print("TEMPORAL VISUALIZATIONS")
print("=" * 40)

print("Hourly activity chart created.")
print("Weekday activity chart created.")
print("Cluster hourly heatmap created.")

print("\nAll visualizations saved successfully!")
print("Output folder:", output_path)
