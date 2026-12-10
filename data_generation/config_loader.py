
import yaml
from pathlib import Path

# Locate project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load configuration file
CONFIG_PATH = PROJECT_ROOT / "config.yaml"

with open(CONFIG_PATH, "r") as file:
    CONFIG = yaml.safe_load(file)


def get_config(section, key):
    return CONFIG[section][key]


if __name__ == "__main__":
    print("GEOPULSE CONFIGURATION")
    print("=" * 35)

    print("Project:", CONFIG["project"]["name"])

    print(
        "Speed threshold:",
        get_config("cleaning", "speed_threshold")
    )

    print(
        "DBSCAN distance:",
        get_config("clustering", "eps_distance")
    )

    print(
        "Minimum samples:",
        get_config("clustering", "min_samples")
    )

    print("\nConfiguration loaded successfully!")
