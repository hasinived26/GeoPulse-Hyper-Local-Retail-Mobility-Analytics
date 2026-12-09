import subprocess
import sys
import logging
from pathlib import Path

# Project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Create logs directory
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)

# Configure logging
LOG_FILE = LOG_DIR / "pipeline.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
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
logger.info("=" * 50)

# Execute pipeline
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

    except subprocess.CalledProcessError as error:
        logger.exception(
            "STAGE %s FAILED: %s",
            number,
            stage_name
        )
        logger.error("Pipeline stopped due to an error.")
        sys.exit(1)

# Final status
logger.info("=" * 50)
logger.info("GEOPULSE PIPELINE COMPLETED SUCCESSFULLY")
logger.info("=" * 50)
