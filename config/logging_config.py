"""
logging_config.py
-----------------
Sets up Python logging for the whole ETL pipeline.

Every log message is written to TWO places:
  1. The console (so you can watch the pipeline run)
  2. logs/etl_pipeline.log (so you have a permanent record)

Example log line:
  2026-12-27 10:30:00 - INFO - Products Extracted: 50
"""

import logging
import os

# Project root folder = the folder that contains this "config" folder
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FOLDER = os.path.join(PROJECT_DIR, "logs")
LOG_FILE = os.path.join(LOG_FOLDER, "etl_pipeline.log")


def setup_logging():
    """Configure logging once, at the start of main.py."""
    os.makedirs(LOG_FOLDER, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),  # write to file
            logging.StreamHandler(),                          # print to console
        ],
    )

    # Libraries (matplotlib, MySQL driver) also log at INFO level.
    # Show only their warnings/errors, so our log stays readable.
    for library in ["matplotlib", "mysql.connector"]:
        logging.getLogger(library).setLevel(logging.WARNING)
