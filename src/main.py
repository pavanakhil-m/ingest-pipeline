import os
import sys

from extract import extract_all_locations
from load import load_all_data
from transform import transform_all_data

# Add the project root (parent of this file's directory) to sys.path so that
# `config` can be imported regardless of the current working directory.
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import logging

from config.config import API_BASE_URL, DB_CONFIG, LOCATIONS

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


def run_pipeline():
    """Execute the complete ETL pipeline."""
    logger.info("Starting weather pipeline")

    # Extract
    logger.info("Phase 1: Extract")
    raw_data = extract_all_locations(API_BASE_URL, LOCATIONS)

    if not raw_data:
        logger.error("No data extracted. Aborting pipeline.")
        return False

    # Transform
    logger.info("Phase 2: Transform")
    transformed_data = transform_all_data(raw_data)

    # Load
    logger.info("Phase 3: Load")
    results = load_all_data(transformed_data, DB_CONFIG)

    logger.info(f"Pipeline complete. Results: {results}")
    return True


if __name__ == "__main__":
    success = run_pipeline()
    exit(0 if success else 1)
