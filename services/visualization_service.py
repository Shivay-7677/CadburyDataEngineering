"""
visualization_service.py  -  10 MATPLOTLIB CHARTS
-------------------------------------------------
Every chart is saved as a PNG file in reports/charts.

Style used in every chart:
  * one Cadbury purple for single-series bar / line charts
  * values written on top of the bars, light grid, no top/right border
  * pie charts always show a legend with the names, so colour is not
    the only way to tell slices apart
"""

import logging
import os

import matplotlib
matplotlib.use("Agg")   # draw charts into files, no pop-up window needed
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

logger = logging.getLogger(__name__)

PURPLE = "#5B2A86"
TEXT_GREY = "#444444"
# Colours for pie slices, always used in this order
SLICE_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600",
                "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
# Status colours: green = good, amber = warning, red = problem
STATUS_COLORS = {"Available": "#0aac23", "Low Stock": "#fbb315", "Out of Stock": "#dc3c3d"}
VALID_COLOR, REJECTED_COLOR = "#0aac23", "#dc3c3d"

# Show axis numbers with commas, e.g. 150000 -> 150,000
comma_format = FuncFormatter(lambda value, _: f"{value:,.0f}")


def style_axes(ax, title, y_label=None):
    """Common look for bar and line charts."""
    ax.set_title(title, fontsize=13, fontweight="bold", loc="left")
    if y_label:
        ax.set_ylabel(y_label)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)   # grid lines behind the bars


def save(fig, folder, file_name):
    fig.tight_layout()
    fig.savefig(os.path.join(folder, file_name), dpi=120)
    plt.close(fig)


def bar_chart(series, title, y_label, folder, file_name, rotate_labels=False):
    """Vertical bar chart for a pandas Series (index = labels, values = heights)."""
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.bar(series.index.astype(str), series.values, color=PURPLE, width=0.6)
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in series.values],
                 padding=3, fontsize=9, color=TEXT_GREY)
    ax.yaxis.set_major_formatter(comma_format)
    style_axes(ax, title, y_label)
    # Long names (more than 12 letters) would overlap, so tilt them
    if rotate_labels or series.index.astype(str).str.len().max() > 12:
        plt.setp(ax.get_xticklabels(), rotation=35, ha="right")
    save(fig, folder, file_name)


def pie_chart(series, title, folder, file_name, colors, value_prefix=""):
    """Pie chart with percentages inside and a legend with names + values."""
    fig, ax = plt.subplots(figsize=(8, 5.5))
    wedges, _, _ = ax.pie(
        series.values, colors=colors, startangle=90, counterclock=False,
        autopct="%1.1f%%", pctdistance=0.72,
        wedgeprops={"edgecolor": "white", "linewidth": 2},
        textprops={"color": "white", "fontsize": 10, "fontweight": "bold"})
    legend_labels = [f"{name}: {value_prefix}{value:,.0f}"
                     for name, value in series.items()]
    ax.legend(wedges, legend_labels, loc="center left", bbox_to_anchor=(1, 0.5), frameon=False)
    ax.set_title(title, fontsize=13, fontweight="bold", loc="left")
    ax.axis("equal")
    save(fig, folder, file_name)


# ----------------------------------------------------------------------
# The 10 charts
# ----------------------------------------------------------------------
def create_all_charts(sales, inventory, summary, folder):
    os.makedirs(folder, exist_ok=True)

    # 1. Top 5 products by revenue
    top_products = sales.groupby("product_name")["net_amount"].sum().nlargest(5)
    bar_chart(top_products, "Top 5 Products by Revenue", "Revenue (₹)",
              folder, "top_5_products.png")

    # 2. Monthly sales trend (line chart with light fill below the line)
    monthly = sales.groupby("sales_year_month")["net_amount"].sum().sort_index()
    fig, ax = plt.subplots(figsize=(11, 5.5))
    ax.plot(monthly.index, monthly.values, color=PURPLE, linewidth=2, marker="o", markersize=6)
    ax.fill_between(monthly.index, monthly.values, color=PURPLE, alpha=0.1)
    ax.yaxis.set_major_formatter(comma_format)
    ax.set_ylim(bottom=0)
    style_axes(ax, "Monthly Sales Trend", "Revenue (₹)")
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    save(fig, folder, "monthly_sales_trend.png")

    # 3. Region-wise revenue distribution
    region = sales.groupby("region")["net_amount"].sum().sort_values(ascending=False)
    pie_chart(region, "Region-wise Revenue Distribution", folder,
              "region_sales_distribution.png", SLICE_COLORS[:len(region)], value_prefix="₹")

    # 4. Product-wise profit (top 10 products, so the labels stay readable)
    profit = sales.groupby("product_name")["profit"].sum().nlargest(10)
    bar_chart(profit, "Product-wise Profit (Top 10)", "Profit (₹)",
              folder, "product_profit.png", rotate_labels=True)

    # 5. Inventory stock status
    status = inventory["stock_status"].value_counts()
    pie_chart(status, "Inventory Stock Status", folder, "inventory_stock_status.png",
              [STATUS_COLORS.get(name, "#999999") for name in status.index])

    # 6. Valid vs rejected records (grouped bar chart)
    fig, ax = plt.subplots(figsize=(10, 5.5))
    positions = range(len(summary))
    width = 0.38
    valid_bars = ax.bar([p - width / 2 for p in positions], summary["valid_records"],
                        width, color=VALID_COLOR, label="Valid Records")
    rejected_bars = ax.bar([p + width / 2 for p in positions], summary["rejected_records"],
                           width, color=REJECTED_COLOR, label="Rejected Records")
    ax.bar_label(valid_bars, padding=3, fontsize=9, color=TEXT_GREY)
    ax.bar_label(rejected_bars, padding=3, fontsize=9, color=TEXT_GREY)
    ax.set_xticks(list(positions))
    ax.set_xticklabels(summary["dataset_name"].str.title())
    ax.legend(frameon=False)
    style_axes(ax, "Valid vs Rejected Records", "Records")
    save(fig, folder, "data_quality_analysis.png")

    # 7. Category-wise revenue
    category = sales.groupby("category")["net_amount"].sum().sort_values(ascending=False)
    bar_chart(category, "Category-wise Revenue", "Revenue (₹)",
              folder, "category_revenue.png")

    # 8. Top 5 retailers (horizontal bar chart, biggest at the top)
    retailers = sales.groupby("retailer_name")["net_amount"].sum().nlargest(5).sort_values()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    bars = ax.barh(retailers.index, retailers.values, color=PURPLE, height=0.6)
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in retailers.values],
                 padding=3, fontsize=9, color=TEXT_GREY)
    ax.xaxis.set_major_formatter(comma_format)
    style_axes(ax, "Top 5 Retailers by Revenue")
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color="#e6e6e6", linewidth=0.8)
    ax.set_xlabel("Revenue (₹)")
    save(fig, folder, "top_5_retailers.png")

    # 9. Payment mode distribution
    payment = sales["payment_mode"].value_counts()
    pie_chart(payment, "Payment Mode Distribution (Transactions)", folder,
              "payment_mode_distribution.png", SLICE_COLORS[:len(payment)])

    # 10. Warehouse-wise inventory value
    warehouse = inventory.groupby("warehouse_name")["inventory_value"].sum().sort_values(
        ascending=False)
    bar_chart(warehouse, "Warehouse-wise Inventory Value", "Inventory Value (₹)",
              folder, "warehouse_inventory_value.png", rotate_labels=True)

    logger.info(f"Charts Generated Successfully: 10 charts in {folder}")
