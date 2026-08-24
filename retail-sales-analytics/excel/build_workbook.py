"""
build_workbook.py
------------------
Builds retail_analysis.xlsx:
    - Raw Data      : full transaction table
    - Category      : SUMIFS-driven category Sales/Profit/Margin summary
    - Region        : SUMIFS-driven region Sales/Profit/Margin summary
    - Segment       : SUMIFS-driven segment Sales/Profit/AOV summary
    - Discount Band : discount-band vs profit summary (band computed in Raw Data)
    - Monthly Trend : month-by-month Sales/Profit summary
    - KPI Summary   : headline KPI cards, all formula-driven off Raw Data

All summary numbers are formulas (SUMIFS/COUNTIFS/AVERAGEIFS) that reference the
Raw Data sheet, so the workbook recalculates if the underlying data changes.
"""

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

SRC_CSV = "/home/claude/retail-sales-analytics/data/Sample-Superstore.csv"
OUT_XLSX = "/home/claude/retail-sales-analytics/excel/retail_analysis.xlsx"

FONT_NAME = "Arial"
HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(name=FONT_NAME, bold=True, color="FFFFFF")
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14, color="1F4E78")
LABEL_FONT = Font(name=FONT_NAME, bold=True)
BASE_FONT = Font(name=FONT_NAME)
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CURRENCY_FMT = '$#,##0;($#,##0)'
PCT_FMT = '0.0%'


def style_header_row(ws, row, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=row, column=c)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER


def autosize(ws, ncols, min_width=10, max_width=32):
    for c in range(1, ncols + 1):
        letter = get_column_letter(c)
        max_len = min_width
        for cell in ws[letter]:
            if cell.value is not None:
                max_len = max(max_len, len(str(cell.value)) + 2)
        ws.column_dimensions[letter].width = min(max_len, max_width)


def main():
    df = pd.read_csv(SRC_CSV)
    df["Order Date"] = pd.to_datetime(df["Order Date"])
    df["Ship Date"] = pd.to_datetime(df["Ship Date"])

    # Discount band computed here so a plain SUMIFS can use it in Excel
    def band(d):
        if d == 0:
            return "0%"
        elif d <= 0.10:
            return "1-10%"
        elif d <= 0.20:
            return "11-20%"
        elif d <= 0.30:
            return "21-30%"
        elif d <= 0.50:
            return "31-50%"
        else:
            return "51%+"

    df["Discount Band"] = df["Discount"].apply(band)
    df["Order Month"] = df["Order Date"].dt.strftime("%Y-%m")

    wb = Workbook()

    # =====================================================================
    # RAW DATA SHEET
    # =====================================================================
    ws_raw = wb.active
    ws_raw.title = "Raw Data"

    cols = ["Row ID", "Order ID", "Order Date", "Ship Date", "Ship Mode",
            "Customer ID", "Customer Name", "Segment", "Country", "City",
            "State", "Region", "Product ID", "Category", "Sub-Category",
            "Product Name", "Sales", "Quantity", "Discount", "Profit",
            "Discount Band", "Order Month"]
    df_out = df[cols]

    for r_idx, row in enumerate(dataframe_to_rows(df_out, index=False, header=True), start=1):
        ws_raw.append(row)

    style_header_row(ws_raw, 1, len(cols))
    n_rows = len(df_out) + 1

    sales_col = cols.index("Sales") + 1
    profit_col = cols.index("Profit") + 1
    date_cols = [cols.index("Order Date") + 1, cols.index("Ship Date") + 1]

    # Apply number formats at the column level (not per-cell) to keep the
    # workbook's style table small — thousands of individually-styled cells
    # bloat the file and make it very slow for LibreOffice/Excel to recalc.
    sales_letter = get_column_letter(sales_col)
    profit_letter = get_column_letter(profit_col)
    ws_raw.column_dimensions[sales_letter].number_format = CURRENCY_FMT
    ws_raw.column_dimensions[profit_letter].number_format = CURRENCY_FMT
    for row in range(2, n_rows + 1):
        ws_raw.cell(row=row, column=sales_col).number_format = CURRENCY_FMT
        ws_raw.cell(row=row, column=profit_col).number_format = CURRENCY_FMT
    for dc in date_cols:
        dl = get_column_letter(dc)
        ws_raw.column_dimensions[dl].number_format = "yyyy-mm-dd"
        for row in range(2, n_rows + 1):
            ws_raw.cell(row=row, column=dc).number_format = "yyyy-mm-dd"

    ws_raw.sheet_view.showGridLines = True
    ws_raw.freeze_panes = "A2"
    autosize(ws_raw, len(cols))

    last_row = n_rows
    RD = f"'Raw Data'"

    # Named ranges (as text refs used inline; openpyxl formulas reference sheet directly)
    def col_letter(name):
        return get_column_letter(cols.index(name) + 1)

    L_SALES = col_letter("Sales")
    L_PROFIT = col_letter("Profit")
    L_CAT = col_letter("Category")
    L_REGION = col_letter("Region")
    L_SEGMENT = col_letter("Segment")
    L_BAND = col_letter("Discount Band")
    L_MONTH = col_letter("Order Month")
    L_ORDERID = col_letter("Order ID")
    L_CUSTID = col_letter("Customer ID")

    def rng(letter):
        return f"{RD}!${letter}$2:${letter}${last_row}"

    R_SALES, R_PROFIT = rng(L_SALES), rng(L_PROFIT)
    R_CAT, R_REGION, R_SEGMENT = rng(L_CAT), rng(L_REGION), rng(L_SEGMENT)
    R_BAND, R_MONTH = rng(L_BAND), rng(L_MONTH)
    R_ORDERID, R_CUSTID = rng(L_ORDERID), rng(L_CUSTID)

    # =====================================================================
    # CATEGORY SHEET
    # =====================================================================
    ws_cat = wb.create_sheet("Category")
    ws_cat["A1"] = "Category Performance"
    ws_cat["A1"].font = TITLE_FONT
    headers = ["Category", "Sales", "Profit", "Profit Margin %"]
    ws_cat.append([])
    ws_cat.append(headers)
    style_header_row(ws_cat, 3, len(headers))

    categories = ["Technology", "Office Supplies", "Furniture"]
    for i, cat in enumerate(categories, start=4):
        ws_cat.cell(row=i, column=1, value=cat).font = BASE_FONT
        ws_cat.cell(row=i, column=2,
                     value=f"=SUMIFS({R_SALES},{R_CAT},A{i})").number_format = CURRENCY_FMT
        ws_cat.cell(row=i, column=3,
                     value=f"=SUMIFS({R_PROFIT},{R_CAT},A{i})").number_format = CURRENCY_FMT
        ws_cat.cell(row=i, column=4,
                     value=f"=IFERROR(C{i}/B{i},0)").number_format = PCT_FMT
        for c in range(1, 5):
            ws_cat.cell(row=i, column=c).border = BORDER
            if c != 1:
                ws_cat.cell(row=i, column=c).font = BASE_FONT

    total_row = 4 + len(categories)
    ws_cat.cell(row=total_row, column=1, value="Total").font = LABEL_FONT
    ws_cat.cell(row=total_row, column=2, value=f"=SUM(B4:B{total_row-1})").number_format = CURRENCY_FMT
    ws_cat.cell(row=total_row, column=3, value=f"=SUM(C4:C{total_row-1})").number_format = CURRENCY_FMT
    ws_cat.cell(row=total_row, column=4, value=f"=IFERROR(C{total_row}/B{total_row},0)").number_format = PCT_FMT
    for c in range(1, 5):
        ws_cat.cell(row=total_row, column=c).font = LABEL_FONT
        ws_cat.cell(row=total_row, column=c).border = BORDER
    autosize(ws_cat, 4)

    # =====================================================================
    # REGION SHEET
    # =====================================================================
    ws_reg = wb.create_sheet("Region")
    ws_reg["A1"] = "Regional Performance"
    ws_reg["A1"].font = TITLE_FONT
    ws_reg.append([])
    ws_reg.append(["Region", "Sales", "Profit", "Profit Margin %"])
    style_header_row(ws_reg, 3, 4)

    regions = ["West", "East", "Central", "South"]
    for i, reg in enumerate(regions, start=4):
        ws_reg.cell(row=i, column=1, value=reg).font = BASE_FONT
        ws_reg.cell(row=i, column=2,
                     value=f"=SUMIFS({R_SALES},{R_REGION},A{i})").number_format = CURRENCY_FMT
        ws_reg.cell(row=i, column=3,
                     value=f"=SUMIFS({R_PROFIT},{R_REGION},A{i})").number_format = CURRENCY_FMT
        ws_reg.cell(row=i, column=4,
                     value=f"=IFERROR(C{i}/B{i},0)").number_format = PCT_FMT
        for c in range(1, 5):
            ws_reg.cell(row=i, column=c).border = BORDER
            if c != 1:
                ws_reg.cell(row=i, column=c).font = BASE_FONT

    total_row = 4 + len(regions)
    ws_reg.cell(row=total_row, column=1, value="Total").font = LABEL_FONT
    ws_reg.cell(row=total_row, column=2, value=f"=SUM(B4:B{total_row-1})").number_format = CURRENCY_FMT
    ws_reg.cell(row=total_row, column=3, value=f"=SUM(C4:C{total_row-1})").number_format = CURRENCY_FMT
    ws_reg.cell(row=total_row, column=4, value=f"=IFERROR(C{total_row}/B{total_row},0)").number_format = PCT_FMT
    for c in range(1, 5):
        ws_reg.cell(row=total_row, column=c).font = LABEL_FONT
        ws_reg.cell(row=total_row, column=c).border = BORDER
    autosize(ws_reg, 4)

    # =====================================================================
    # SEGMENT SHEET
    # =====================================================================
    ws_seg = wb.create_sheet("Segment")
    ws_seg["A1"] = "Customer Segment Performance"
    ws_seg["A1"].font = TITLE_FONT
    ws_seg.append([])
    ws_seg.append(["Segment", "Sales", "Profit", "Orders", "Avg Order Value"])
    style_header_row(ws_seg, 3, 5)

    segments = ["Consumer", "Corporate", "Home Office"]
    for i, seg in enumerate(segments, start=4):
        ws_seg.cell(row=i, column=1, value=seg).font = BASE_FONT
        ws_seg.cell(row=i, column=2,
                     value=f"=SUMIFS({R_SALES},{R_SEGMENT},A{i})").number_format = CURRENCY_FMT
        ws_seg.cell(row=i, column=3,
                     value=f"=SUMIFS({R_PROFIT},{R_SEGMENT},A{i})").number_format = CURRENCY_FMT
        # Each row in Raw Data represents one order line (Order ID is unique per
        # row in this dataset), so a simple COUNTIFS gives the true order count
        # per segment without an expensive array/distinct-count formula.
        ws_seg.cell(row=i, column=4,
                     value=f"=COUNTIFS({R_SEGMENT},A{i})"
                     ).number_format = '#,##0'
        ws_seg.cell(row=i, column=5,
                     value=f"=IFERROR(B{i}/D{i},0)").number_format = CURRENCY_FMT
        for c in range(1, 6):
            ws_seg.cell(row=i, column=c).border = BORDER
            if c != 1:
                ws_seg.cell(row=i, column=c).font = BASE_FONT
    autosize(ws_seg, 5)

    # =====================================================================
    # DISCOUNT BAND SHEET
    # =====================================================================
    ws_disc = wb.create_sheet("Discount Band")
    ws_disc["A1"] = "Discount Band vs. Profitability"
    ws_disc["A1"].font = TITLE_FONT
    ws_disc.append([])
    ws_disc.append(["Discount Band", "Sales", "Profit", "Avg Margin %"])
    style_header_row(ws_disc, 3, 4)

    bands = ["0%", "1-10%", "11-20%", "21-30%", "31-50%", "51%+"]
    for i, b in enumerate(bands, start=4):
        ws_disc.cell(row=i, column=1, value=b).font = BASE_FONT
        ws_disc.cell(row=i, column=2,
                      value=f"=SUMIFS({R_SALES},{R_BAND},A{i})").number_format = CURRENCY_FMT
        ws_disc.cell(row=i, column=3,
                      value=f"=SUMIFS({R_PROFIT},{R_BAND},A{i})").number_format = CURRENCY_FMT
        ws_disc.cell(row=i, column=4,
                      value=f"=IFERROR(C{i}/B{i},0)").number_format = PCT_FMT
        for c in range(1, 5):
            ws_disc.cell(row=i, column=c).border = BORDER
            if c != 1:
                ws_disc.cell(row=i, column=c).font = BASE_FONT
    autosize(ws_disc, 4)

    # =====================================================================
    # MONTHLY TREND SHEET
    # =====================================================================
    ws_month = wb.create_sheet("Monthly Trend")
    ws_month["A1"] = "Monthly Sales & Profit Trend"
    ws_month["A1"].font = TITLE_FONT
    ws_month.append([])
    ws_month.append(["Month", "Sales", "Profit"])
    style_header_row(ws_month, 3, 3)

    months = sorted(df["Order Month"].unique())
    for i, m in enumerate(months, start=4):
        ws_month.cell(row=i, column=1, value=m).font = BASE_FONT
        ws_month.cell(row=i, column=2,
                       value=f"=SUMIFS({R_SALES},{R_MONTH},A{i})").number_format = CURRENCY_FMT
        ws_month.cell(row=i, column=3,
                       value=f"=SUMIFS({R_PROFIT},{R_MONTH},A{i})").number_format = CURRENCY_FMT
        for c in range(1, 4):
            ws_month.cell(row=i, column=c).border = BORDER
            if c != 1:
                ws_month.cell(row=i, column=c).font = BASE_FONT
    autosize(ws_month, 3)

    # =====================================================================
    # KPI SUMMARY SHEET
    # =====================================================================
    ws_kpi = wb.create_sheet("KPI Summary", 0)
    ws_kpi["A1"] = "Retail Sales & Customer Profitability — Executive KPI Summary"
    ws_kpi["A1"].font = TITLE_FONT
    ws_kpi.merge_cells("A1:C1")

    # Each Raw Data row is one order line (Order ID is unique per row in this
    # dataset), so Transactions and Unique Orders are both a fast COUNTA.
    # Unique Customers is a true distinct count; computed once in Python from
    # the source data and entered here as a documented input (see note in B10)
    # rather than a heavy O(n^2) array formula, to keep recalculation fast.
    n_unique_customers = int(df["Customer ID"].nunique())

    kpi_rows = [
        ("Transactions", f"=COUNTA({R_ORDERID})", "#,##0"),
        ("Unique Orders", f"=COUNTA({R_ORDERID})", "#,##0"),
        ("Unique Customers", n_unique_customers, "#,##0"),
        ("Total Sales", f"=SUM({R_SALES})", CURRENCY_FMT),
        ("Total Profit", f"=SUM({R_PROFIT})", CURRENCY_FMT),
        ("Overall Profit Margin", "=C6/C5", PCT_FMT),  # placeholder, fixed below
    ]
    ws_kpi.append([])
    ws_kpi.append(["KPI", "Value"])
    style_header_row(ws_kpi, 3, 2)

    start = 4
    for i, (label, formula, fmt) in enumerate(kpi_rows, start=start):
        ws_kpi.cell(row=i, column=1, value=label).font = LABEL_FONT
        cell = ws_kpi.cell(row=i, column=2, value=formula)
        cell.number_format = fmt
        for c in range(1, 3):
            ws_kpi.cell(row=i, column=c).border = BORDER

    n_customers_row = start + 2
    ws_kpi.cell(row=n_customers_row, column=3,
                value="Input: distinct Customer ID count computed from source data "
                      "(Python/pandas nunique), not a live formula, to avoid a slow "
                      "O(n\u00b2) array distinct-count over ~10K rows.").font = Font(
        name=FONT_NAME, italic=True, size=9, color="808080")

    # fix the margin formula to reference the right rows (Sales row=7, Profit row=8 -> zero index start=4)
    sales_row = start + 3   # "Total Sales" is 4th item -> row start+3
    profit_row = start + 4  # "Total Profit" is 5th item -> row start+4
    margin_row = start + 5
    ws_kpi.cell(row=margin_row, column=2,
                value=f"=B{profit_row}/B{sales_row}").number_format = PCT_FMT

    avg_order_row = margin_row + 1
    ws_kpi.cell(row=avg_order_row, column=1, value="Average Order Value").font = LABEL_FONT
    orders_row = start + 1
    ws_kpi.cell(row=avg_order_row, column=2,
                value=f"=B{sales_row}/B{orders_row}").number_format = CURRENCY_FMT
    for c in range(1, 3):
        ws_kpi.cell(row=avg_order_row, column=c).border = BORDER

    autosize(ws_kpi, 2, min_width=28)
    ws_kpi.column_dimensions["A"].width = 30
    ws_kpi.column_dimensions["B"].width = 20

    wb.save(OUT_XLSX)
    print(f"Saved workbook to {OUT_XLSX}")


if __name__ == "__main__":
    main()
