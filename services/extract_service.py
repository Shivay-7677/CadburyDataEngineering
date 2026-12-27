"""
extract_service.py  -  PHASE 1: DATA EXTRACTION
-----------------------------------------------
Reads the four raw CSV files into four separate Pandas DataFrames.

Why dtype=str?
    We read EVERY column as text. That way nothing is changed while reading
    (e.g. "0012" stays "0012", "abc" in a number column does not crash).
    The cleaning phase converts columns to the correct types later, and the
    rejected files can still show the exact original values.

Why keep_default_na=False?
    Empty cells stay as "" (empty text) instead of becoming NaN.
    Cleaning task 9 then replaces "" with missing values on purpose.
"""

import logging
import os

import pandas as pd

logger = logging.getLogger(__name__)

# dataset name  ->  file name inside data/raw
SOURCE_FILES = {
    "products": "products.csv",
    "retailers": "retailers.csv",
    "sales": "sales.csv",
    "inventory": "inventory.csv",
}


def extract_file(raw_folder, file_name):
    """Read one CSV file. Raises FileNotFoundError if the file is missing."""
    file_path = os.path.join(raw_folder, file_name)

    # Task 3: verify that the source file exists
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Source file not found: {file_path}")

    # Task 1: read the CSV file
    df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
    return df


def extract_all(raw_folder):
    """
    Read all four CSV files.
    Returns a dictionary:  {"products": DataFrame, "retailers": DataFrame, ...}
    """
    logger.info("Phase 1 - Data Extraction Started")
    dataframes = {}

    for dataset_name, file_name in SOURCE_FILES.items():
        try:
            df = extract_file(raw_folder, file_name)
        except FileNotFoundError as error:
            # Task 6: handle file-not-found, log it, and stop the pipeline
            logger.error(str(error))
            raise

        dataframes[dataset_name] = df  # Task 2: one DataFrame per dataset

        # Task 4 + 5: display records and capture the total count
        print(f"\n--- {file_name}: first 5 records ---")
        print(df.head())
        print(f"Shape (rows, columns): {df.shape}")
        print(f"Columns: {list(df.columns)}")

        # Task 7: record extraction status in the log
        logger.info(f"{dataset_name.title()} Extracted: {len(df)}")

    logger.info("Phase 1 - Data Extraction Completed")
    return dataframes
