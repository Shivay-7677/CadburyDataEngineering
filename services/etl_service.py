"""
etl_service.py  -  THE PIPELINE CONTROLLER
------------------------------------------
Runs every phase in order and saves the output files:

  1. Extract      -> read data/raw/*.csv
  2. Explore      -> reports/csv/data_exploration_report.csv
  3. Clean
  4. Validate     -> data/cleaned/*.csv  and  data/rejected/*.csv
  5. Transform    -> data/consolidated/*.csv
  6. Load MySQL   -> 12 tables
  7. Analytics    -> 25 Pandas results + 12 reports in reports/csv
  8. Charts       -> 10 PNG files in reports/charts

Each service file does the work; this file only connects them together.
"""

import logging
import os
import time
from datetime import datetime

import pandas as pd

from services import (analytics_service, cleaning_service, exploration_service,
                      extract_service, load_service, transformation_service,
                      validation_service, visualization_service)

logger = logging.getLogger(__name__)

# ----------------------------------------------------------------------
# Folder paths (all relative to the project folder)
# ----------------------------------------------------------------------
PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(PROJECT_DIR, "data", "raw")
CLEANED_DIR = os.path.join(PROJECT_DIR, "data", "cleaned")
REJECTED_DIR = os.path.join(PROJECT_DIR, "data", "rejected")
CONSOLIDATED_DIR = os.path.join(PROJECT_DIR, "data", "consolidated")
REPORTS_CSV_DIR = os.path.join(PROJECT_DIR, "reports", "csv")
CHARTS_DIR = os.path.join(PROJECT_DIR, "reports", "charts")
CREATE_TABLES_SQL = os.path.join(PROJECT_DIR, "sql", "create_tables.sql")


def save_csv(df, folder, file_name):
    os.makedirs(folder, exist_ok=True)
    df.to_csv(os.path.join(folder, file_name), index=False)


def build_execution_summary(raw, valid, rejected, batch_id):
    """One row per dataset: extracted / valid / rejected counts (calculated, never typed in)."""
    rows = []
    for name in raw:
        extracted = len(raw[name])
        rows.append({
            "batch_id": batch_id,
            "dataset_name": name,
            "extracted_records": extracted,
            "valid_records": len(valid[name]),
            "rejected_records": len(rejected[name]),
            "rejection_percentage": round(len(rejected[name]) / extracted * 100, 2)
            if extracted else 0,
            "executed_at": datetime.now().replace(microsecond=0),
        })
    summary = pd.DataFrame(rows)

    # Check required by the case study: extracted = valid + rejected
    total_extracted = summary["extracted_records"].sum()
    total_valid = summary["valid_records"].sum()
    total_rejected = summary["rejected_records"].sum()
    if total_extracted != total_valid + total_rejected:
        raise ValueError("Record count mismatch: extracted != valid + rejected")
    logger.info(f"Reconciliation OK: {total_extracted} extracted = "
                f"{total_valid} valid + {total_rejected} rejected")
    return summary


def build_etl_summary_report(summary, batch_id, start_time, mysql_status):
    """Key-value table describing the whole run (for etl_summary_report.csv)."""
    total_extracted = int(summary["extracted_records"].sum())
    total_valid = int(summary["valid_records"].sum())
    total_rejected = int(summary["rejected_records"].sum())
    return pd.DataFrame([
        ("batch_id", batch_id),
        ("started_at", datetime.fromtimestamp(start_time).strftime("%Y-%m-%d %H:%M:%S")),
        ("total_extracted_records", total_extracted),
        ("total_valid_records", total_valid),
        ("total_rejected_records", total_rejected),
        ("data_acceptance_rate_pct", round(total_valid / total_extracted * 100, 2)),
        ("data_rejection_rate_pct", round(total_rejected / total_extracted * 100, 2)),
        ("mysql_load_status", mysql_status),
        ("execution_time_seconds", round(time.time() - start_time, 2)),
    ], columns=["metric", "value"])


def run_pipeline():
    start_time = time.time()
    batch_id = datetime.now().strftime("BATCH_%Y%m%d_%H%M%S")
    logger.info("Cadbury ETL Pipeline Started")
    logger.info(f"Batch ID: {batch_id}")

    # ---------------- Phase 1: Extract ----------------
    raw = extract_service.extract_all(RAW_DIR)

    # ---------------- Phase 2: Explore ----------------
    exploration_report = exploration_service.explore_all(raw)
    save_csv(exploration_report, REPORTS_CSV_DIR, "data_exploration_report.csv")

    # ---------------- Phase 3: Clean ------------------
    cleaned = cleaning_service.clean_all(raw)

    # ---------------- Phase 4: Validate ---------------
    valid, rejected = validation_service.validate_all(cleaned, raw, batch_id)
    all_rejected = validation_service.consolidate_rejected(rejected)

    for name in valid:
        save_csv(valid[name], CLEANED_DIR, f"cleaned_{name}.csv")
        save_csv(rejected[name], REJECTED_DIR, f"rejected_{name}.csv")
    save_csv(all_rejected, REJECTED_DIR, "consolidated_rejected.csv")

    summary = build_execution_summary(raw, valid, rejected, batch_id)

    # ---------------- Phase 5: Transform --------------
    transformed = transformation_service.transform_all(valid)
    consolidated_sales = transformed["consolidated_sales"]
    consolidated_inventory = transformed["consolidated_inventory"]
    save_csv(consolidated_sales, CONSOLIDATED_DIR, "consolidated_sales.csv")
    save_csv(consolidated_inventory, CONSOLIDATED_DIR, "consolidated_inventory.csv")

    # ---------------- Phase 6: Load into MySQL --------
    tables = {
        "products": valid["products"],
        "retailers": valid["retailers"],
        "sales": valid["sales"],
        "inventory": valid["inventory"],
        "consolidated_sales": consolidated_sales,
        "consolidated_inventory": consolidated_inventory,
        "rejected_products": rejected["products"],
        "rejected_retailers": rejected["retailers"],
        "rejected_sales": rejected["sales"],
        "rejected_inventory": rejected["inventory"],
        "consolidated_rejected_records": all_rejected,
        "etl_execution_summary": summary,
    }
    try:
        load_service.load_all(tables, CREATE_TABLES_SQL)
        mysql_status = "Success"
    except Exception as error:
        # The CSV outputs are still useful, so log the problem and keep going
        logger.error(f"MySQL Data Loading Failed: {error}")
        mysql_status = "Failed"

    # ---------------- Analytics + Reports -------------
    results = analytics_service.run_pandas_analytics(
        consolidated_sales, consolidated_inventory,
        transformed["products_without_sales"], transformed["retailers_without_sales"],
        summary)
    analytics_service.print_pandas_analytics(results)

    etl_summary = build_etl_summary_report(summary, batch_id, start_time, mysql_status)
    reports = analytics_service.build_reports(
        consolidated_sales, consolidated_inventory, summary, etl_summary)
    analytics_service.save_reports(reports, REPORTS_CSV_DIR)

    # ---------------- Charts --------------------------
    visualization_service.create_all_charts(
        consolidated_sales, consolidated_inventory, summary, CHARTS_DIR)

    # ---------------- Final summary -------------------
    print("\n" + "=" * 70)
    print("ETL EXECUTION SUMMARY")
    print("=" * 70)
    print(summary[["dataset_name", "extracted_records", "valid_records",
                   "rejected_records", "rejection_percentage"]].to_string(index=False))

    elapsed = round(time.time() - start_time, 2)
    if mysql_status == "Success":
        logger.info("ETL Pipeline Completed Successfully")
    else:
        logger.warning("ETL Pipeline Completed, but MySQL loading failed (see error above)")
    logger.info(f"Total Execution Time: {elapsed} seconds")
    return mysql_status == "Success"
