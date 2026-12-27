"""
exploration_service.py  -  PHASE 2: DATA EXPLORATION
----------------------------------------------------
Looks at the raw data BEFORE cleaning, to understand its structure and quality.
Nothing is changed here - we only print information and build a small report.

Output: reports/csv/data_exploration_report.csv
        (dataset name, total records, missing values, duplicate records)
"""

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Text columns whose categories are worth looking at (unique() / value_counts())
CATEGORY_COLUMNS = {
    "products": ["category", "status"],
    "retailers": ["retailer_type", "region", "status"],
    "sales": ["payment_mode", "payment_status"],
    "inventory": ["warehouse_city"],
}

# Columns that should be numbers (used for min / max / mean)
NUMBER_COLUMNS = {
    "products": ["weight_grams", "cost_price", "selling_price"],
    "retailers": [],
    "sales": ["quantity", "unit_price", "discount_percentage"],
    "inventory": ["opening_stock", "received_stock", "dispatched_stock",
                  "damaged_stock", "reorder_level"],
}


def print_title(text):
    print("\n" + "=" * 70)
    print(text)
    print("=" * 70)


def explore_dataset(dataset_name, df):
    """Print exploration details for one dataset and return its summary row."""
    print_title(f"DATA EXPLORATION - {dataset_name.upper()}")

    # Empty text "" counts as a missing value
    df = df.replace("", np.nan)

    print("\nFirst 5 records:\n", df.head())
    print("\nLast 5 records:\n", df.tail())
    print("\nShape (rows, columns):", df.shape)
    print("\nColumn names:", list(df.columns))
    print("\nData types:\n", df.dtypes)

    print("\nDataset information:")
    df.info()

    print("\nStatistical summary:\n", df.describe())

    missing_per_column = df.isnull().sum()
    print("\nMissing values per column:\n", missing_per_column)

    duplicate_count = df.duplicated().sum()
    print("\nFully duplicated rows:", duplicate_count)

    for column in CATEGORY_COLUMNS[dataset_name]:
        if column in df.columns:
            print(f"\nUnique values in '{column}':", df[column].unique())
            print(f"Record count per '{column}':\n", df[column].value_counts())

    for column in NUMBER_COLUMNS[dataset_name]:
        if column in df.columns:
            # Raw data is text, so convert to numbers first ("abc" becomes NaN)
            numbers = pd.to_numeric(df[column], errors="coerce")
            print(f"\n'{column}'  min = {numbers.min()}   max = {numbers.max()}")

    if dataset_name == "products" and "selling_price" in df.columns:
        average_price = pd.to_numeric(df["selling_price"], errors="coerce").mean()
        print(f"\nAverage product selling price: {average_price:.2f}")

    return {
        "dataset_name": dataset_name,
        "total_records": len(df),
        "total_columns": len(df.columns),
        "missing_values": int(missing_per_column.sum()),
        "duplicate_records": int(duplicate_count),
    }


def explore_all(dataframes):
    """Explore every dataset and return the exploration report as a DataFrame."""
    logger.info("Phase 2 - Data Exploration Started")

    report_rows = []
    for dataset_name, df in dataframes.items():
        report_rows.append(explore_dataset(dataset_name, df))

    report = pd.DataFrame(report_rows)
    print_title("DATA EXPLORATION REPORT")
    print(report)

    logger.info("Data Exploration Completed")
    return report
