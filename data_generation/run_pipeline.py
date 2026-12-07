import subprocess
import sys
from pathlib import Path

# Get project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Define pipeline stages in execution order
pipeline_stages = [
    ("Clean GPS Dataset", "data_generation/clean_dataset.py"),

    ("Validate Cleaned Dataset",
     "data_generation/validate_cleaned_data.py"),

    ("Generate Trajectory Summary",
     "data_generation/trajectory_summary.py"),

    ("Perform DBSCAN Clustering",
     "data_generation/dbscan_clustering.py"),

    ("Analyse Geographical Hotspots",
     "data_generation/analyze_hotspots.py"),

    ("Analyse Temporal Activity",
     "data_generation/temporal_activity_analysis.py")
]

print("=" * 55)
print("GEOPULSE DATA PIPELINE")
print("=" * 55)

# Execute each pipeline stage
for number, (stage_name, script_path) in enumerate(
    pipeline_stages, start=1
):

    print(f"\nSTAGE {number}: {stage_name}")
    print("-" * 55)

    try:
        subprocess.run(
            [sys.executable, script_path],
            cwd=PROJECT_ROOT,
            check=True
        )

        print(f"\nCompleted: {stage_name}")

    except subprocess.CalledProcessError:
        print(f"\nPipeline failed at: {stage_name}")
        sys.exit(1)

# Final status
print("\n" + "=" * 55)
print("GEOPULSE PIPELINE COMPLETED SUCCESSFULLY!")
print("=" * 55)
