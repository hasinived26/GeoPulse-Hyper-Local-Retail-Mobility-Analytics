
import subprocess
import sys
import logging
from pathlib import Path

from config_loader import CONFIG

# Project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Logging directory
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

LOG_FILE = PROJECT_ROOT / CONFIG["paths"]["log_file"]
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ],
    force=True
)

logger = logging.getLogger(__name__)

# Pipeline stages
pipeline_stages = [
    ("Clean GPS Dataset", "data_generation/clean_dataset.py"),
    ("Validate Dataset", "data_generation/validate_cleaned_data.py"),
    ("Generate Trajectory Summary", "data_generation/trajectory_summary.py"),
    ("Perform DBSCAN Clustering", "data_generation/dbscan_clustering.py"),
    ("Analyse Geographical Hotspots", "data_generation/analyze_hotspots.py"),
    ("Analyse Temporal Activity", "data_generation/temporal_activity_analysis.py")
]

logger.info("=" * 50)
logger.info("GEOPULSE DATA PIPELINE STARTED")
logger.info("Project: %s", CONFIG["project"]["name"])
logger.info("=" * 50)

# Execute pipeline stages
for number, (stage_name, script_path) in enumerate(
    pipeline_stages, start=1
):

    logger.info("STAGE %s STARTED: %s", number, stage_name)

    try:
        subprocess.run(
            [sys.executable, script_path],
            cwd=PROJECT_ROOT,
            check=True
        )

        logger.info("STAGE %s COMPLETED: %s", number, stage_name)

    except subprocess.CalledProcessError:
        logger.exception("STAGE %s FAILED: %s", number, stage_name)
        logger.error("Pipeline stopped.")
        sys.exit(1)

logger.info("=" * 50)
logger.info("GEOPULSE PIPELINE COMPLETED SUCCESSFULLY")
logger.info("=" * 50)
