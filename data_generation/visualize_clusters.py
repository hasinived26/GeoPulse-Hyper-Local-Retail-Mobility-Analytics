
import pandas as pd
import folium
from pathlib import Path

# Load DBSCAN results
df = pd.read_csv("data/processed/gps_clusters.csv")
summary = pd.read_csv("data/processed/cluster_summary.csv")

# Calculate map centre
center_lat = df["Latitude"].mean()
center_lon = df["Longitude"].mean()

# Create interactive map
cluster_map = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=13,
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
    attr="Tiles © Esri"
)

# Colours for clusters
colors = [
    "blue", "red", "green", "purple",
    "orange", "darkblue", "darkgreen"
]

# Plot each cluster
for i, cluster_id in enumerate(sorted(df["Cluster"].unique())):

    color = colors[i % len(colors)]

    cluster_points = df[df["Cluster"] == cluster_id]

    if cluster_id == -1:
        layer_name = "Noise Points"
        color = "gray"
    else:
        layer_name = f"Cluster {cluster_id}"

    layer = folium.FeatureGroup(name=layer_name)

    # Plot GPS points
    for _, row in cluster_points.iterrows():

        folium.CircleMarker(
            location=[
                row["Latitude"],
                row["Longitude"]
            ],
            radius=3,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.6,
            popup=f"""
            Cluster: {cluster_id}<br>
            Latitude: {row['Latitude']}<br>
            Longitude: {row['Longitude']}
            """
        ).add_to(layer)

    layer.add_to(cluster_map)


# Add cluster centres
center_layer = folium.FeatureGroup(
    name="Cluster Centres"
)

for _, row in summary.iterrows():

    folium.Marker(
        location=[
            row["Center_Latitude"],
            row["Center_Longitude"]
        ],
        popup=f"""
        Cluster: {int(row['Cluster'])}<br>
        GPS Points: {int(row['GPS_Points'])}
        """,
        tooltip=f"Cluster {int(row['Cluster'])}: {int(row['GPS_Points'])} points",
        icon=folium.Icon(
            color="black",
            icon="info-sign"
        )
    ).add_to(center_layer)

center_layer.add_to(cluster_map)

# Add layer control
folium.LayerControl(collapsed=False).add_to(cluster_map)

# Save map
output_path = Path(
    "data/processed/visualizations/dbscan_cluster_map.html"
)

output_path.parent.mkdir(
    parents=True,
    exist_ok=True
)

cluster_map.save(str(output_path))

# Display summary
print("DBSCAN CLUSTER MAP")
print("=" * 40)

print("Total GPS points:", len(df))
print("Number of clusters:", len(summary))
print("Noise points:", (df["Cluster"] == -1).sum())

print("\nMap generated successfully!")
print("Saved to:", output_path)
