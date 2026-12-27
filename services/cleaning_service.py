"""
cleaning_service.py  -  PHASE 3: DATA CLEANING
----------------------------------------------
Fixes formatting problems so that the data can be validated correctly.

IMPORTANT RULES (from the case study):
  * No record is deleted here. Every row stays in the DataFrame.
    Bad rows are separated later, in the validation phase.
  * Duplicates are only MARKED (column "is_duplicate"), not removed.
  * Missing mandatory fields are NOT filled with made-up values.
    Only optional descriptive fields get a default such as "Unknown".

Two helper columns are added to every dataset:
  source_row_number : the row number in the original CSV file
                      (row 1 is the header, so the first data row is 2)
  is_duplicate      : True if the ID already appeared in an earlier row
"""

import logging
import string

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# Lookup tables used to standardize values (key = lowercase spelling)
# ----------------------------------------------------------------------
REGION_MAP = {
    "north": "North", "n": "North",
    "south": "South", "s": "South",
    "east": "East", "e": "East",
    "west": "West", "w": "West",
}

PAYMENT_MODE_MAP = {
    "cash": "Cash",
    "upi": "UPI", "gpay": "UPI", "phonepe": "UPI", "paytm": "UPI",
    "card": "Card", "debit card": "Card", "credit card": "Card",
    "credit": "Credit",
}

CATEGORY_MAP = {
    "chocolate": "Chocolate", "chocolates": "Chocolate", "choco": "Chocolate",
    "dark chocolate": "Dark Chocolate", "dark choco": "Dark Chocolate",
    "wafer": "Wafer", "wafers": "Wafer",
    "gift pack": "Gift Pack", "giftpack": "Gift Pack", "gift-pack": "Gift Pack",
    "biscuit": "Biscuit", "biscuits": "Biscuit",
    "candy": "Candy", "candies": "Candy",
}

# Old or alternative city names -> one standard name
CITY_MAP = {
    "Bangalore": "Bengaluru",
    "Bombay": "Mumbai",
    "Calcutta": "Kolkata",
    "Madras": "Chennai",
    "New Delhi": "Delhi",
    "Gurgaon": "Gurugram",
}


# ----------------------------------------------------------------------
# Small reusable cleaning steps (used by all four datasets)
# ----------------------------------------------------------------------
def standardize_column_names(df):
    """Task 2: ' Product Name ' -> 'product_name'"""
    df.columns = (
        df.columns.str.strip().str.lower().str.replace(" ", "_").str.replace("-", "_")
    )
    return df


def strip_spaces(df):
    """Task 1: remove leading and trailing spaces from every text column."""
    for column in df.columns:
        if df[column].dtype == object:
            df[column] = df[column].str.strip()
    return df


def replace_empty_with_nan(df):
    """Task 9: empty text "" becomes a real missing value (NaN)."""
    return df.replace("", np.nan)


def to_number(series):
    """Task 7: text -> number. Values like 'abc' become NaN (validation rejects them)."""
    return pd.to_numeric(series, errors="coerce")


def to_date(series):
    """
    Task 8: text -> datetime. Invalid dates become NaT (validation rejects them).
    Step 1: read dates written as YYYY-MM-DD (e.g. 2024-03-15).
    Step 2: any other style (e.g. 15-03-2024, 15/03/2024) is read day-first,
            which is the normal Indian date style.
    """
    iso_dates = pd.to_datetime(series, format="%Y-%m-%d", errors="coerce")
    other_dates = pd.to_datetime(series, format="mixed", dayfirst=True, errors="coerce")
    return iso_dates.fillna(other_dates)


def capitalize_words(series):
    """
    Task 3: consistent case for names.
    "dairy milk silk 125g" -> "Dairy Milk Silk 125g"
    (str.title() would give "125G", because it also capitalizes after a digit)
    """
    # string.capwords capitalizes the first letter of every word.
    # isinstance check: missing names (NaN) are left as they are.
    return series.apply(lambda name: string.capwords(name) if isinstance(name, str) else name)


def standardize_with_map(series, lookup):
    """Use the lookup table; if a value is not in the table keep it in Title Case
    (so wrong values like 'Central' remain visible and get rejected later)."""
    return series.str.lower().map(lookup).fillna(series.str.title())


def prepare(df):
    """Steps that every dataset needs, done in the same order."""
    df = df.copy()
    df = standardize_column_names(df)
    df["source_row_number"] = df.index + 2   # +2 because row 1 is the CSV header
    df = strip_spaces(df)
    df = replace_empty_with_nan(df)
    return df


def mark_duplicates(df, id_column):
    """Task 6: identify duplicate IDs. The first row is kept as the original,
    every later row with the same ID is marked as a duplicate."""
    df["is_duplicate"] = df.duplicated(subset=[id_column], keep="first") & df[id_column].notna()
    return df


# ----------------------------------------------------------------------
# One cleaning function per dataset
# ----------------------------------------------------------------------
def clean_products(df):
    df = prepare(df)

    df["product_id"] = df["product_id"].str.upper()                       # Task 5
    df["product_name"] = capitalize_words(df["product_name"])                 # Task 3
    df["category"] = standardize_with_map(df["category"], CATEGORY_MAP)   # Task 11
    df["status"] = df["status"].str.title()

    for column in ["weight_grams", "cost_price", "selling_price"]:
        df[column] = to_number(df[column])

    # Task 12: optional descriptive field -> default value
    df["manufacturing_location"] = df["manufacturing_location"].str.title().fillna("Unknown")

    return mark_duplicates(df, "product_id")


def clean_retailers(df):
    df = prepare(df)

    df["retailer_id"] = df["retailer_id"].str.upper()
    df["retailer_name"] = capitalize_words(df["retailer_name"])
    df["retailer_type"] = df["retailer_type"].str.title().fillna("Unknown")
    df["city"] = df["city"].str.title().replace(CITY_MAP)                 # Task 4
    df["state"] = df["state"].str.title()
    df["region"] = standardize_with_map(df["region"], REGION_MAP)
    df["status"] = df["status"].str.title().fillna("Unknown")

    # Keep only the digits of the phone number: "98765-43210" -> "9876543210"
    df["contact_number"] = df["contact_number"].str.replace(r"\D", "", regex=True)

    df["registration_date"] = to_date(df["registration_date"])

    return mark_duplicates(df, "retailer_id")


def clean_sales(df):
    df = prepare(df)

    df["sales_id"] = df["sales_id"].str.upper()
    df["product_id"] = df["product_id"].str.upper()
    df["retailer_id"] = df["retailer_id"].str.upper()
    df["payment_mode"] = standardize_with_map(df["payment_mode"], PAYMENT_MODE_MAP)  # Task 10
    df["payment_status"] = df["payment_status"].str.title()

    for column in ["quantity", "unit_price", "discount_percentage"]:
        df[column] = to_number(df[column])

    df["sales_date"] = to_date(df["sales_date"])

    return mark_duplicates(df, "sales_id")


def clean_inventory(df):
    df = prepare(df)

    df["inventory_id"] = df["inventory_id"].str.upper()
    df["product_id"] = df["product_id"].str.upper()
    df["warehouse_name"] = df["warehouse_name"].str.title()
    df["warehouse_city"] = df["warehouse_city"].str.title().replace(CITY_MAP).fillna("Unknown")

    for column in ["opening_stock", "received_stock", "dispatched_stock",
                   "damaged_stock", "reorder_level"]:
        df[column] = to_number(df[column])

    df["last_updated"] = to_date(df["last_updated"])

    return mark_duplicates(df, "inventory_id")


def clean_all(raw):
    """Clean all four datasets. 'raw' is the dictionary from extract_all()."""
    logger.info("Phase 3 - Data Cleaning Started")

    cleaned = {
        "products": clean_products(raw["products"]),
        "retailers": clean_retailers(raw["retailers"]),
        "sales": clean_sales(raw["sales"]),
        "inventory": clean_inventory(raw["inventory"]),
    }

    for name, df in cleaned.items():
        logger.info(f"{name.title()} Cleaned: {len(df)} records "
                    f"({int(df['is_duplicate'].sum())} duplicate IDs found)")

    logger.info("Data Cleaning Completed")
    return cleaned
