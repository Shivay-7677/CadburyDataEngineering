"""
main.py - starting point of the Cadbury ETL pipeline.

Run from the project folder:
    python main.py
"""

import logging
import sys

from config.logging_config import setup_logging
from services.etl_service import run_pipeline


def main():
    setup_logging()
    logger = logging.getLogger(__name__)

    try:
        success = run_pipeline()
    except FileNotFoundError:
        logger.error("ETL Pipeline Stopped: put all four CSV files in data/raw and run again")
        sys.exit(1)
    except Exception:
        # logger.exception also writes the full error details (traceback) to the log
        logger.exception("ETL Pipeline Failed")
        sys.exit(1)

    sys.exit(0 if success else 2)


if __name__ == "__main__":
    main()
