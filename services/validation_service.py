"""
validation_service.py  -  PHASE 4: DATA VALIDATION
--------------------------------------------------
Applies the business rules (P01-P07, R01-R07, S01-S10, I01-I07) and splits
every dataset into:
    valid records     -> go forward to transformation and MySQL
    rejected records  -> saved with the reason(s) they failed

How a rule is written:
    ("P04", "Weight must be greater than zero", df["weight_grams"] > 0)
     rule id   message shown in the rejected file   True = row PASSES the rule

A row can fail several rules. All failed messages are joined together, e.g.
    "P05: Cost price must be greater than zero; P06: Selling price is lower than cost price"

Rejected records keep the ORIGINAL source values (from the raw CSV) plus:
    source_file, source_row_number, record_id, rejection_reason, rejected_at, batch_id
"""

import logging
from datetime import datetime

import pandas as pd

from services.cleaning_service import standardize_column_names

logger = logging.getLogger(__name__)

VALID_REGIONS = ["North", "South", "East", "West"]
VALID_STATUS = ["Active", "Inactive"]
VALID_PAYMENT_MODES = ["Cash", "UPI", "Card", "Credit"]
VALID_PAYMENT_STATUS = ["Paid", "Pending"]


# ----------------------------------------------------------------------
# Rule lists - one function per dataset
# ----------------------------------------------------------------------
def product_rules(df):
    return [
        ("P01", "Invalid product ID format (expected P001)",
         df["product_id"].str.match(r"^P\d{3,}$", na=False)),
        ("P02", "Duplicate product ID", ~df["is_duplicate"]),
        ("P03", "Product name is missing", df["product_name"].notna()),
        ("P04", "Weight must be greater than zero", df["weight_grams"] > 0),
        ("P05", "Cost price must be greater than zero", df["cost_price"] > 0),
        ("P06", "Selling price is lower than cost price",
         df["selling_price"] >= df["cost_price"]),
        ("P07", "Status must be Active or Inactive", df["status"].isin(VALID_STATUS)),
    ]


def retailer_rules(df):
    today = pd.Timestamp.today().normalize()
    return [
        ("R01", "Invalid retailer ID format (expected R001)",
         df["retailer_id"].str.match(r"^R\d{3,}$", na=False)),
        ("R02", "Duplicate retailer ID", ~df["is_duplicate"]),
        ("R03", "Retailer name is missing", df["retailer_name"].notna()),
        ("R04", "Invalid contact number (must be 10 digits)",
         df["contact_number"].str.fullmatch(r"\d{10}", na=False)),
        ("R05", "Region must be North, South, East or West",
         df["region"].isin(VALID_REGIONS)),
        ("R06", "Invalid registration date",
         df["registration_date"].notna() & (df["registration_date"] <= today)),
        ("R07", "City or state is missing", df["city"].notna() & df["state"].notna()),
    ]


def sales_rules(df, valid_product_ids, valid_retailer_ids):
    today = pd.Timestamp.today().normalize()
    return [
        ("S01", "Duplicate or missing sales ID",
         df["sales_id"].notna() & ~df["is_duplicate"]),
        ("S02", "Product ID does not exist in valid products",
         df["product_id"].isin(valid_product_ids)),
        ("S03", "Retailer ID does not exist in valid retailers",
         df["retailer_id"].isin(valid_retailer_ids)),
        ("S04", "Quantity must be greater than zero", df["quantity"] > 0),
        ("S05", "Unit price must be greater than zero", df["unit_price"] > 0),
        ("S06", "Discount must be between 0 and 100",
         df["discount_percentage"].between(0, 100)),
        ("S07", "Sales date is missing or invalid", df["sales_date"].notna()),
        # A missing date already failed S07, so S08 only checks real dates
        ("S08", "Sales date is in the future",
         df["sales_date"].isna() | (df["sales_date"] <= today)),
        ("S09", "Invalid payment mode", df["payment_mode"].isin(VALID_PAYMENT_MODES)),
        ("S10", "Payment status must be Paid or Pending",
         df["payment_status"].isin(VALID_PAYMENT_STATUS)),
    ]


def inventory_rules(df, valid_product_ids):
    today = pd.Timestamp.today().normalize()
    stock_columns = ["opening_stock", "received_stock", "dispatched_stock", "damaged_stock"]
    available_stock = df["opening_stock"] + df["received_stock"]
    used_stock = df["dispatched_stock"] + df["damaged_stock"]
    return [
        ("I01", "Duplicate or missing inventory ID",
         df["inventory_id"].notna() & ~df["is_duplicate"]),
        ("I02", "Product ID does not exist in valid products",
         df["product_id"].isin(valid_product_ids)),
        # (df >= 0).all(axis=1) is True only if ALL four stock values are 0 or more
        ("I03", "Stock quantity is negative or missing", (df[stock_columns] >= 0).all(axis=1)),
        ("I04", "Warehouse name is missing", df["warehouse_name"].notna()),
        ("I05", "Reorder level must be greater than zero", df["reorder_level"] > 0),
        ("I06", "Invalid last updated date",
         df["last_updated"].notna() & (df["last_updated"] <= today)),
        ("I07", "Insufficient available stock (dispatched + damaged > available)",
         used_stock <= available_stock),
    ]


# ----------------------------------------------------------------------
# Generic logic shared by all datasets
# ----------------------------------------------------------------------
def collect_reasons(df, rules):
    """Return one text per row with every rule that row failed ("" = passed all)."""
    reasons = pd.Series("", index=df.index)
    for rule_id, message, passed in rules:
        failed = ~passed
        reasons[failed] = reasons[failed] + f"{rule_id}: {message}; "
    return reasons.str.rstrip("; ")


def split_valid_rejected(clean_df, raw_df, rules, id_column, source_file, batch_id):
    """
    clean_df : the cleaned DataFrame (used to check the rules)
    raw_df   : the original extracted DataFrame (used to keep original values)
    Both have the same row index, so row 5 in one is row 5 in the other.
    """
    reasons = collect_reasons(clean_df, rules)
    is_valid = reasons == ""

    # Valid records: cleaned values, helper columns removed
    valid = clean_df[is_valid].drop(columns=["is_duplicate", "source_row_number"])

    # Rejected records: ORIGINAL values + rejection details
    rejected = standardize_column_names(raw_df.copy())[~is_valid]
    rejected["source_file"] = source_file
    rejected["source_row_number"] = clean_df.loc[~is_valid, "source_row_number"]
    rejected["record_id"] = clean_df.loc[~is_valid, id_column].fillna("UNKNOWN")
    rejected["rejection_reason"] = reasons[~is_valid]
    rejected["rejected_at"] = datetime.now().replace(microsecond=0)
    rejected["batch_id"] = batch_id

    return valid.reset_index(drop=True), rejected.reset_index(drop=True)


def validate_all(cleaned, raw, batch_id):
    """
    Validate all four datasets.
    Order matters: products and retailers first, because sales and inventory
    must reference VALID product and retailer IDs (rules S02, S03, I02).
    """
    logger.info("Phase 4 - Data Validation Started")
    valid, rejected = {}, {}

    df = cleaned["products"]
    valid["products"], rejected["products"] = split_valid_rejected(
        df, raw["products"], product_rules(df), "product_id", "products.csv", batch_id)

    df = cleaned["retailers"]
    valid["retailers"], rejected["retailers"] = split_valid_rejected(
        df, raw["retailers"], retailer_rules(df), "retailer_id", "retailers.csv", batch_id)

    valid_product_ids = valid["products"]["product_id"]
    valid_retailer_ids = valid["retailers"]["retailer_id"]

    df = cleaned["sales"]
    valid["sales"], rejected["sales"] = split_valid_rejected(
        df, raw["sales"], sales_rules(df, valid_product_ids, valid_retailer_ids),
        "sales_id", "sales.csv", batch_id)

    df = cleaned["inventory"]
    valid["inventory"], rejected["inventory"] = split_valid_rejected(
        df, raw["inventory"], inventory_rules(df, valid_product_ids),
        "inventory_id", "inventory.csv", batch_id)

    for name in valid:
        logger.info(f"{name.title()}: {len(valid[name])} valid, {len(rejected[name])} rejected")

    total_valid = sum(len(df) for df in valid.values())
    total_rejected = sum(len(df) for df in rejected.values())
    logger.info("Data Validation Completed")
    logger.info(f"Valid Records: {total_valid}")
    logger.info(f"Rejected Records: {total_rejected}")

    return valid, rejected


def consolidate_rejected(rejected):
    """Concatenation: combine the rejection details of all four datasets into one table."""
    common_columns = ["source_file", "source_row_number", "record_id",
                      "rejection_reason", "rejected_at", "batch_id"]
    all_rejected = pd.concat(
        [df[common_columns] for df in rejected.values()], ignore_index=True)
    return all_rejected
