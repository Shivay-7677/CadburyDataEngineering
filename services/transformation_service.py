"""
transformation_service.py  -  PHASE 5: TRANSFORMATION & CONSOLIDATION
---------------------------------------------------------------------
1. Sales transformation      : revenue, discount, cost, profit, date parts
2. Inventory transformation  : available / closing stock, value, stock status
3. Consolidation (merging)   : join sales + products + retailers
                               join inventory + products
4. Join-based checks         : products without sales, retailers without sales,
                               unmatched product / inventory references

Sales and inventory are kept as two SEPARATE consolidated datasets.
If we joined them together, a product stored in 3 warehouses would repeat
every sale 3 times and the revenue would be counted 3 times.
"""

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# 10.1 Sales transformation
# ----------------------------------------------------------------------
def transform_sales(sales, products):
    """Add the calculated columns to the valid sales records."""
    # cost_price lives in products, so bring it in with an INNER JOIN
    df = sales.merge(products[["product_id", "cost_price"]], on="product_id", how="inner")

    df["gross_amount"] = df["quantity"] * df["unit_price"]
    df["discount_amount"] = df["gross_amount"] * df["discount_percentage"] / 100
    df["net_amount"] = df["gross_amount"] - df["discount_amount"]
    df["total_cost"] = df["quantity"] * df["cost_price"]
    df["profit"] = df["net_amount"] - df["total_cost"]

    # Profit margin: avoid dividing by zero when net_amount is 0 (e.g. 100% discount)
    df["profit_margin"] = np.where(
        df["net_amount"] != 0, df["profit"] / df["net_amount"] * 100, 0)

    # Round money columns to 2 decimal places
    money_columns = ["gross_amount", "discount_amount", "net_amount",
                     "total_cost", "profit", "profit_margin"]
    df[money_columns] = df[money_columns].round(2)

    # Date parts (datetime operations with .dt)
    df["sales_month"] = df["sales_date"].dt.month
    df["sales_year"] = df["sales_date"].dt.year
    df["sales_quarter"] = df["sales_date"].dt.quarter
    df["sales_year_month"] = df["sales_date"].dt.strftime("%Y-%m")   # e.g. "2024-03", for monthly trends

    return df


# ----------------------------------------------------------------------
# 10.2 Inventory transformation
# ----------------------------------------------------------------------
def transform_inventory(inventory, products):
    """Add stock calculations and the stock status to the valid inventory records."""
    df = inventory.merge(products[["product_id", "cost_price"]], on="product_id", how="inner")

    df["available_stock"] = df["opening_stock"] + df["received_stock"]
    df["closing_stock"] = df["available_stock"] - df["dispatched_stock"] - df["damaged_stock"]
    df["inventory_value"] = (df["closing_stock"] * df["cost_price"]).round(2)

    # np.select checks the conditions in order and picks the matching label
    conditions = [
        df["closing_stock"] == 0,
        (df["closing_stock"] > 0) & (df["closing_stock"] <= df["reorder_level"]),
        df["closing_stock"] > df["reorder_level"],
    ]
    labels = ["Out of Stock", "Low Stock", "Available"]
    df["stock_status"] = np.select(conditions, labels, default="Unknown")

    return df


# ----------------------------------------------------------------------
# 10.3 Consolidation and merging
# ----------------------------------------------------------------------
CONSOLIDATED_SALES_COLUMNS = [
    "sales_id", "product_id", "product_name", "category",
    "retailer_id", "retailer_name", "city", "state", "region",
    "sales_date", "quantity", "unit_price", "cost_price",
    "gross_amount", "discount_amount", "net_amount", "total_cost",
    "profit", "profit_margin", "payment_mode", "payment_status",
    "sales_month", "sales_year", "sales_quarter", "sales_year_month",
]

CONSOLIDATED_INVENTORY_COLUMNS = [
    "inventory_id", "product_id", "product_name", "category",
    "warehouse_name", "warehouse_city",
    "opening_stock", "received_stock", "dispatched_stock", "damaged_stock",
    "available_stock", "closing_stock", "reorder_level",
    "inventory_value", "stock_status",
]


def build_consolidated_sales(transformed_sales, products, retailers):
    """INNER JOIN sales + products, then INNER JOIN with retailers."""
    df = transformed_sales.merge(
        products[["product_id", "product_name", "category"]], on="product_id", how="inner")
    df = df.merge(
        retailers[["retailer_id", "retailer_name", "city", "state", "region"]],
        on="retailer_id", how="inner")
    logger.info("Consolidated Sales Generated")
    return df[CONSOLIDATED_SALES_COLUMNS]


def build_consolidated_inventory(transformed_inventory, products):
    """INNER JOIN inventory + products."""
    df = transformed_inventory.merge(
        products[["product_id", "product_name", "category"]], on="product_id", how="inner")
    logger.info("Consolidated Inventory Generated")
    return df[CONSOLIDATED_INVENTORY_COLUMNS]


def find_products_without_sales(products, sales):
    """LEFT JOIN products -> sales. Rows with no match ('left_only') have no sales."""
    sold = sales[["product_id"]].drop_duplicates()
    merged = products.merge(sold, on="product_id", how="left", indicator=True)
    return merged[merged["_merge"] == "left_only"].drop(columns="_merge")


def find_retailers_without_sales(retailers, sales):
    """LEFT JOIN retailers -> sales. Rows with no match have no transactions."""
    buyers = sales[["retailer_id"]].drop_duplicates()
    merged = retailers.merge(buyers, on="retailer_id", how="left", indicator=True)
    return merged[merged["_merge"] == "left_only"].drop(columns="_merge")


def find_unmatched_product_inventory(products, inventory):
    """
    OUTER JOIN products <-> inventory.
      left_only  = product exists but has NO inventory record
      right_only = inventory record points to a product that is not a valid product
    """
    stocked = inventory[["product_id"]].drop_duplicates()
    merged = products[["product_id", "product_name"]].merge(
        stocked, on="product_id", how="outer", indicator=True)
    unmatched = merged[merged["_merge"] != "both"].copy()
    unmatched["issue"] = unmatched["_merge"].map({
        "left_only": "Product has no inventory record",
        "right_only": "Inventory references an unknown product",
    })
    return unmatched.drop(columns="_merge")


def transform_all(valid):
    """Run the whole transformation phase and return every result in a dictionary."""
    logger.info("Phase 5 - Data Transformation Started")

    products, retailers = valid["products"], valid["retailers"]

    sales = transform_sales(valid["sales"], products)
    inventory = transform_inventory(valid["inventory"], products)
    logger.info("Data Transformation Completed")

    result = {
        "consolidated_sales": build_consolidated_sales(sales, products, retailers),
        "consolidated_inventory": build_consolidated_inventory(inventory, products),
        "products_without_sales": find_products_without_sales(products, valid["sales"]),
        "retailers_without_sales": find_retailers_without_sales(retailers, valid["sales"]),
        "unmatched_product_inventory": find_unmatched_product_inventory(
            products, valid["inventory"]),
    }

    logger.info(f"Products without sales: {len(result['products_without_sales'])}")
    logger.info(f"Retailers without transactions: {len(result['retailers_without_sales'])}")
    logger.info(f"Unmatched product/inventory references: "
                f"{len(result['unmatched_product_inventory'])}")
    return result
