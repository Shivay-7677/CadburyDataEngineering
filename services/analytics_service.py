"""
analytics_service.py  -  PANDAS ANALYTICS + BUSINESS REPORTS
------------------------------------------------------------
Part A: the 25 Pandas analytics assignments (printed on the console)
Part B: the 12 business reports (saved in reports/csv)

Short names used below:
    sales     = consolidated_sales DataFrame
    inventory = consolidated_inventory DataFrame
"""

import logging
import os

import pandas as pd

logger = logging.getLogger(__name__)


# ======================================================================
# PART A - 25 PANDAS ANALYTICS
# ======================================================================
def revenue_by(sales, column):
    """Group By helper: total net revenue for each value of 'column', highest first."""
    return sales.groupby(column)["net_amount"].sum().sort_values(ascending=False).round(2)


def run_pandas_analytics(sales, inventory, products_without_sales,
                         retailers_without_sales, summary):
    """Calculate all 25 assignments and return them in a dictionary."""
    results = {}

    # ---- Totals (aggregation) -------------------------------------------
    results["01_total_transactions"] = len(sales)
    results["02_total_quantity_sold"] = int(sales["quantity"].sum())
    results["03_total_gross_revenue"] = round(sales["gross_amount"].sum(), 2)
    results["04_total_net_revenue"] = round(sales["net_amount"].sum(), 2)
    results["05_total_discount"] = round(sales["discount_amount"].sum(), 2)
    results["06_total_profit"] = round(sales["profit"].sum(), 2)
    results["07_average_transaction_value"] = round(sales["net_amount"].mean(), 2)

    # ---- Products (grouping, nlargest, nsmallest) -----------------------
    product_revenue = sales.groupby("product_name")["net_amount"].sum()
    results["08_top_5_products"] = product_revenue.nlargest(5).round(2)
    results["09_bottom_5_products"] = product_revenue.nsmallest(5).round(2)

    # groupby().agg() - several totals at once
    results["10_category_sales"] = sales.groupby("category").agg(
        transactions=("sales_id", "count"),
        quantity=("quantity", "sum"),
        net_revenue=("net_amount", "sum"),
    ).sort_values("net_revenue", ascending=False).round(2)

    results["11_product_profit"] = (
        sales.groupby("product_name")["profit"].sum().sort_values(ascending=False).round(2))

    # ---- Locations ------------------------------------------------------
    results["12_city_revenue"] = revenue_by(sales, "city")
    results["13_state_revenue"] = revenue_by(sales, "state")
    results["14_region_revenue"] = revenue_by(sales, "region")

    # ---- Retailers ------------------------------------------------------
    results["15_top_5_retailers"] = (
        sales.groupby("retailer_name")["net_amount"].sum().nlargest(5).round(2))

    # ---- Time (datetime columns created in transformation) --------------
    results["16_monthly_revenue"] = (
        sales.groupby("sales_year_month")["net_amount"].sum().sort_index().round(2))

    # pivot table: one row per year, one column per quarter
    results["17_quarterly_revenue"] = pd.pivot_table(
        sales, index="sales_year", columns="sales_quarter",
        values="net_amount", aggfunc="sum", fill_value=0).round(2)

    # ---- Payments (filtering) -------------------------------------------
    results["18_payment_mode_counts"] = sales["payment_mode"].value_counts()
    pending = sales[sales["payment_status"] == "Pending"]
    results["19_total_pending_amount"] = round(pending["net_amount"].sum(), 2)

    # ---- Left-join results ----------------------------------------------
    results["20_products_with_zero_sales"] = products_without_sales[["product_id", "product_name"]]
    results["21_retailers_without_transactions"] = retailers_without_sales[
        ["retailer_id", "retailer_name", "city"]]

    # ---- Inventory ------------------------------------------------------
    stock_view = ["product_name", "warehouse_name", "closing_stock", "reorder_level"]
    results["22_low_stock_products"] = inventory[inventory["stock_status"] == "Low Stock"][stock_view]
    results["23_out_of_stock_products"] = inventory[inventory["stock_status"] == "Out of Stock"][stock_view]
    results["24_warehouse_inventory_value"] = (
        inventory.groupby("warehouse_name")["inventory_value"].sum()
        .sort_values(ascending=False).round(2))

    # ---- Data quality ---------------------------------------------------
    results["25_rejection_percentage"] = summary.set_index("dataset_name")["rejection_percentage"]

    return results


def print_pandas_analytics(results):
    print("\n" + "=" * 70)
    print("PANDAS ANALYTICS - 25 ASSIGNMENTS")
    print("=" * 70)
    for name, value in results.items():
        print(f"\n[{name}]")
        print(value)


# ======================================================================
# PART B - 12 BUSINESS REPORTS
# ======================================================================
def sales_summary_by(sales, column):
    """Standard sales totals for one grouping column (used by several reports)."""
    report = sales.groupby(column).agg(
        transactions=("sales_id", "count"),
        quantity_sold=("quantity", "sum"),
        gross_revenue=("gross_amount", "sum"),
        discount=("discount_amount", "sum"),
        net_revenue=("net_amount", "sum"),
        profit=("profit", "sum"),
    ).reset_index()
    return report.sort_values("net_revenue", ascending=False).round(2)


def build_reports(sales, inventory, summary, etl_summary):
    """Return the 12 reports as {file_name: DataFrame}."""
    reports = {}

    reports["product_sales_report.csv"] = sales_summary_by(sales, ["product_id", "product_name"])
    reports["category_sales_report.csv"] = sales_summary_by(sales, "category")
    reports["city_sales_report.csv"] = sales_summary_by(sales, ["city", "state"])
    reports["region_sales_report.csv"] = sales_summary_by(sales, "region")
    reports["retailer_performance_report.csv"] = sales_summary_by(
        sales, ["retailer_id", "retailer_name", "city"])

    monthly = sales_summary_by(sales, "sales_year_month")
    reports["monthly_sales_report.csv"] = monthly.sort_values("sales_year_month")

    profitability = sales_summary_by(sales, ["product_id", "product_name", "category"])
    profitability["profit_margin_pct"] = (
        profitability["profit"] / profitability["net_revenue"] * 100).round(2)
    reports["profitability_report.csv"] = profitability.sort_values("profit", ascending=False)

    reports["pending_payments_report.csv"] = sales[sales["payment_status"] == "Pending"][
        ["sales_id", "sales_date", "retailer_id", "retailer_name", "city",
         "product_name", "net_amount", "payment_mode"]
    ].sort_values("net_amount", ascending=False)

    reports["inventory_status_report.csv"] = inventory.sort_values(
        ["stock_status", "product_name"])

    needs_stock = inventory["stock_status"].isin(["Low Stock", "Out of Stock"])
    low_stock = inventory[needs_stock][
        ["product_id", "product_name", "warehouse_name", "warehouse_city",
         "closing_stock", "reorder_level", "stock_status"]].copy()
    low_stock["units_to_reorder"] = low_stock["reorder_level"] - low_stock["closing_stock"]
    reports["low_stock_report.csv"] = low_stock.sort_values("closing_stock")

    reports["data_quality_report.csv"] = summary
    reports["etl_summary_report.csv"] = etl_summary

    return reports


def save_reports(reports, folder):
    os.makedirs(folder, exist_ok=True)
    for file_name, df in reports.items():
        df.to_csv(os.path.join(folder, file_name), index=False)
    logger.info(f"Business Reports Generated: {len(reports)} files in {folder}")
