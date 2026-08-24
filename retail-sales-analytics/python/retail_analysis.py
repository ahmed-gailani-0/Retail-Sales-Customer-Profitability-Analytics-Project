"""
retail_analysis.py
-------------------
Retail Sales & Customer Profitability Analytics
Python / Pandas data cleaning and exploratory analysis layer.

Run:
    python retail_analysis.py

Produces:
    - Console summary of all key findings
    - PNG charts saved to ../screenshots/ (used as Power BI dashboard mockups)
"""

import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

pd.set_option("display.float_format", lambda x: f"{x:,.2f}")

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "Sample-Superstore.csv")
SCREENSHOT_DIR = os.path.join(os.path.dirname(__file__), "..", "screenshots")
os.makedirs(SCREENSHOT_DIR, exist_ok=True)

CATEGORY_COLORS = {"Technology": "#4C78A8", "Furniture": "#F58518", "Office Supplies": "#54A24B"}
REGION_ORDER = ["West", "East", "Central", "South"]


# ---------------------------------------------------------------------------
# 1. Load & clean
# ---------------------------------------------------------------------------
def load_and_clean(path=DATA_PATH):
    df = pd.read_csv(path)

    # --- data quality checks ---
    n_dupes = df.duplicated(subset=["Order ID", "Product ID", "Customer ID"]).sum()
    n_missing = df.isna().sum().sum()

    # --- type validation / conversion ---
    df["Order Date"] = pd.to_datetime(df["Order Date"])
    df["Ship Date"] = pd.to_datetime(df["Ship Date"])
    for col in ["Sales", "Quantity", "Discount", "Profit"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # --- categorical sanity check ---
    assert set(df["Category"].unique()) == {"Furniture", "Office Supplies", "Technology"}
    assert set(df["Region"].unique()) == {"West", "East", "Central", "South"}

    print(f"Duplicate rows found: {n_dupes}")
    print(f"Missing values found: {n_missing}")
    print(f"Rows after cleaning: {len(df):,}")

    # --- derived analytical fields ---
    df["Profit Margin"] = df["Profit"] / df["Sales"]
    df["Profit per Unit"] = df["Profit"] / df["Quantity"]
    df["Order Year"] = df["Order Date"].dt.year
    df["Order Month"] = df["Order Date"].dt.to_period("M")

    return df


# ---------------------------------------------------------------------------
# 2. KPI summary
# ---------------------------------------------------------------------------
def kpi_summary(df):
    total_sales = df["Sales"].sum()
    total_profit = df["Profit"].sum()
    margin = total_profit / total_sales
    n_orders = df["Order ID"].nunique()
    avg_order_value = total_sales / n_orders
    n_customers = df["Customer ID"].nunique()

    print("\n=== Executive KPIs ===")
    print(f"Transactions:        {len(df):,}")
    print(f"Unique Orders:       {n_orders:,}")
    print(f"Unique Customers:    {n_customers:,}")
    print(f"Total Sales:         ${total_sales:,.0f}")
    print(f"Total Profit:        ${total_profit:,.0f}")
    print(f"Overall Margin:      {margin*100:.1f}%")
    print(f"Avg Order Value:     ${avg_order_value:,.2f}")

    return {
        "total_sales": total_sales, "total_profit": total_profit, "margin": margin,
        "n_orders": n_orders, "avg_order_value": avg_order_value, "n_customers": n_customers,
    }


# ---------------------------------------------------------------------------
# 3. Category performance
# ---------------------------------------------------------------------------
def category_performance(df):
    cat = df.groupby("Category").agg(
        Sales=("Sales", "sum"),
        Profit=("Profit", "sum"),
    )
    cat["Profit Margin %"] = cat["Profit"] / cat["Sales"] * 100
    cat = cat.sort_values("Profit", ascending=False)

    print("\n=== Category Performance ===")
    print(cat)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    order = cat.index.tolist()
    colors = [CATEGORY_COLORS[c] for c in order]

    axes[0].bar(order, cat["Sales"], color=colors)
    axes[0].set_title("Sales by Category")
    axes[0].yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"${x/1000:,.0f}K"))

    axes[1].bar(order, cat["Profit"], color=colors)
    axes[1].set_title("Profit by Category")
    axes[1].yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"${x/1000:,.0f}K"))

    fig.suptitle("Sales vs. Profit by Category — Furniture lags badly on profit despite strong sales")
    fig.tight_layout()
    fig.savefig(os.path.join(SCREENSHOT_DIR, "product_analysis.png"), dpi=150)
    plt.close(fig)
    return cat


# ---------------------------------------------------------------------------
# 4. Regional performance
# ---------------------------------------------------------------------------
def regional_performance(df):
    reg = df.groupby("Region").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    reg = reg.reindex(REGION_ORDER)
    reg = reg.sort_values("Sales", ascending=False)

    print("\n=== Regional Performance ===")
    print(reg)
    return reg


# ---------------------------------------------------------------------------
# 5. Discount vs profit
# ---------------------------------------------------------------------------
def discount_profit_analysis(df):
    bins = [-0.01, 0, 0.1, 0.2, 0.3, 0.5, 1.0]
    labels = ["0%", "1-10%", "11-20%", "21-30%", "31-50%", "51%+"]
    df["Discount Band"] = pd.cut(df["Discount"], bins=bins, labels=labels)

    disc = df.groupby("Discount Band", observed=True).agg(
        Sales=("Sales", "sum"),
        Profit=("Profit", "sum"),
        Avg_Margin=("Profit Margin", "mean"),
    )
    print("\n=== Discount Band vs. Profitability ===")
    print(disc)

    fig, ax1 = plt.subplots(figsize=(8, 4.5))
    ax1.bar(disc.index.astype(str), disc["Profit"], color="#4C78A8", label="Total Profit")
    ax1.set_ylabel("Total Profit ($)")
    ax1.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"${x/1000:,.0f}K"))
    ax1.axhline(0, color="black", linewidth=0.8)
    ax2 = ax1.twinx()
    ax2.plot(disc.index.astype(str), disc["Avg_Margin"] * 100, color="#F58518", marker="o", label="Avg Margin %")
    ax2.set_ylabel("Average Profit Margin (%)")
    fig.suptitle("Higher Discount Bands Erode (and Eventually Reverse) Profit")
    fig.tight_layout()
    fig.savefig(os.path.join(SCREENSHOT_DIR, "profitability_analysis.png"), dpi=150)
    plt.close(fig)

    # products with high sales but weak/negative profitability
    prod = df.groupby(["Category", "Sub-Category"]).agg(
        Sales=("Sales", "sum"), Profit=("Profit", "sum")
    )
    prod["Margin %"] = prod["Profit"] / prod["Sales"] * 100
    flagged = prod[(prod["Sales"] > prod["Sales"].median()) & (prod["Margin %"] < 5)]
    flagged = flagged.sort_values("Sales", ascending=False)
    print("\n=== Sub-Categories Flagged: High Sales, Weak Profitability (<5% margin) ===")
    print(flagged)
    return disc, flagged


# ---------------------------------------------------------------------------
# 6. Customer segments
# ---------------------------------------------------------------------------
def segment_performance(df):
    seg = df.groupby("Segment").agg(
        Sales=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique")
    )
    seg["Avg Order Value"] = seg["Sales"] / seg["Orders"]
    seg = seg.sort_values("Sales", ascending=False)
    print("\n=== Customer Segment Performance ===")
    print(seg)

    top_customers_rev = (
        df.groupby("Customer Name")["Sales"].sum().sort_values(ascending=False).head(10)
    )
    top_customers_profit = (
        df.groupby("Customer Name")["Profit"].sum().sort_values(ascending=False).head(10)
    )
    print("\n=== Top 10 Customers by Revenue ===")
    print(top_customers_rev)
    print("\n=== Top 10 Customers by Profit ===")
    print(top_customers_profit)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.pie(seg["Sales"], labels=seg.index, autopct="%1.0f%%",
           colors=["#4C78A8", "#F58518", "#54A24B"])
    ax.set_title("Revenue Share by Customer Segment")
    fig.tight_layout()
    fig.savefig(os.path.join(SCREENSHOT_DIR, "customer_analysis.png"), dpi=150)
    plt.close(fig)

    return seg, top_customers_rev, top_customers_profit


# ---------------------------------------------------------------------------
# 7. Time series
# ---------------------------------------------------------------------------
def time_series_analysis(df):
    monthly = df.groupby(df["Order Date"].dt.to_period("M")).agg(
        Sales=("Sales", "sum"), Profit=("Profit", "sum")
    )
    monthly.index = monthly.index.to_timestamp()

    yearly = df.groupby("Order Year").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"))
    yoy = yearly.pct_change() * 100
    print("\n=== Year-over-Year Growth (%) ===")
    print(yoy.round(1))

    fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    axes[0].plot(monthly.index, monthly["Sales"], color="#4C78A8")
    axes[0].set_title("Monthly Sales Trend")
    axes[0].yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"${x/1000:,.0f}K"))

    axes[1].plot(monthly.index, monthly["Profit"], color="#54A24B")
    axes[1].set_title("Monthly Profit Trend")
    axes[1].yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"${x/1000:,.0f}K"))

    fig.suptitle("Sales & Profit Over Time")
    fig.tight_layout()
    fig.savefig(os.path.join(SCREENSHOT_DIR, "executive_overview.png"), dpi=150)
    plt.close(fig)

    return monthly, yoy


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main():
    df = load_and_clean()
    kpis = kpi_summary(df)
    cat = category_performance(df)
    reg = regional_performance(df)
    disc, flagged = discount_profit_analysis(df)
    seg, top_rev, top_profit = segment_performance(df)
    monthly, yoy = time_series_analysis(df)

    print("\nAll charts saved to:", SCREENSHOT_DIR)
    return {
        "df": df, "kpis": kpis, "category": cat, "region": reg,
        "discount": disc, "flagged": flagged, "segment": seg,
        "monthly": monthly, "yoy": yoy,
    }


if __name__ == "__main__":
    main()
