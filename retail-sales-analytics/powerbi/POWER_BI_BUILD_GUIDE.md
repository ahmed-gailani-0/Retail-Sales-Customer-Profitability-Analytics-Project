# Power BI Dashboard — Build Guide

A native `.pbix` file can't be generated outside of Power BI Desktop (it's a
proprietary binary format with no public write API), so this folder gives you
everything needed to build the four-page dashboard described in the README in
about 15–20 minutes: the data source, the DAX measures, and the exact layout
for each page. Static previews of what each page produces are in
`../screenshots/`.

## 1. Get the data in

1. Open **Power BI Desktop** → **Get Data** → **Text/CSV**.
2. Point it at `../data/Sample-Superstore.csv`.
3. In Power Query Editor, confirm column types:
   - `Order Date`, `Ship Date` → Date
   - `Sales`, `Profit`, `Discount` → Decimal Number
   - `Quantity` → Whole Number
   - Everything else → Text
4. **Close & Apply**.

## 2. Build a Date table (for clean time-intelligence)

New Table:
```
DateTable = CALENDAR(MIN(Orders[Order Date]), MAX(Orders[Order Date]))
```
Mark it as a Date Table (Table tools → Mark as Date Table), then relate
`DateTable[Date]` → `Orders[Order Date]` (many-to-one).

## 3. Core DAX measures

Create these in a dedicated **Measures** table (New Table → `Measures = {}`,
then add each as a new measure) so they aren't tied to any one column:

```DAX
Total Sales = SUM(Orders[Sales])

Total Profit = SUM(Orders[Profit])

Profit Margin % = DIVIDE([Total Profit], [Total Sales], 0)

Total Orders = DISTINCTCOUNT(Orders[Order ID])

Total Customers = DISTINCTCOUNT(Orders[Customer ID])

Avg Order Value = DIVIDE([Total Sales], [Total Orders], 0)

Sales PY = CALCULATE([Total Sales], SAMEPERIODLASTYEAR(DateTable[Date]))

Sales YoY % = DIVIDE([Total Sales] - [Sales PY], [Sales PY], 0)

Profit per Unit = DIVIDE([Total Profit], SUM(Orders[Quantity]), 0)
```

## 4. Page-by-page build

### Page 1 — Executive Overview
- **Card** visuals: `[Total Sales]`, `[Total Profit]`, `[Profit Margin %]`,
  `[Total Orders]`, `[Total Customers]`, `[Avg Order Value]`
- **Line chart**: `DateTable[Date]` (Month) on X, `[Total Sales]` and
  `[Total Profit]` on Y (dual line)
- **Clustered bar**: `Category` on Y, `[Total Sales]` on X
- **Clustered bar**: `Category` on Y, `[Total Profit]` on X
- **Filled map or bar**: `Region` on axis, `[Total Sales]` as value
- **Table/bar**: Top 10 `Product Name` by `[Total Sales]`

### Page 2 — Product Performance
- **Slicers**: `Category`, `Region`
- **Matrix**: rows = `Category` → `Sub-Category` → `Product Name`;
  values = `[Total Sales]`, `[Total Profit]`, `SUM(Quantity)`,
  `[Profit Margin %]`
- **Scatter chart**: X = `[Total Sales]`, Y = `[Profit Margin %]`,
  details = `Sub-Category`, size = `[Total Profit]` — this is the visual that
  immediately flags Furniture's sub-categories as high-sales/low-margin
  outliers.

### Page 3 — Customer Analytics
- **Donut**: `Segment` by `[Total Sales]`
- **Table**: Top 10 customers by `[Total Sales]` (use a Top N filter on
  `Customer Name`)
- **Table**: Top 10 customers by `[Total Profit]`
- **Card**: `[Avg Order Value]` by segment (small multiples or a bar chart
  with `Segment` on axis)
- **Bar**: orders per customer (bucket `Total Orders` by customer to show
  repeat-purchase concentration)

### Page 4 — Discount & Profitability
- Add a calculated column in Power Query or DAX for discount bands:
  ```DAX
  Discount Band =
  SWITCH(
      TRUE(),
      Orders[Discount] = 0, "0%",
      Orders[Discount] <= 0.1, "1-10%",
      Orders[Discount] <= 0.2, "11-20%",
      Orders[Discount] <= 0.3, "21-30%",
      Orders[Discount] <= 0.5, "31-50%",
      "51%+"
  )
  ```
- **Combo chart**: `Discount Band` on X, `[Total Profit]` as columns,
  `[Profit Margin %]` as a line on secondary axis
- **Scatter**: X = `Discount`, Y = `Profit`, details = `Product Name` — makes
  it easy to spot individual transactions where discounting pushed profit
  negative
- **Table**: `Sub-Category` filtered to `[Profit Margin %] < 5%`, sorted by
  `[Total Sales]` descending, to surface exactly the products called out in
  the README's recommendations section

## 5. Formatting notes
- Use a consistent color per `Category` across every page (Technology,
  Furniture, Office Supplies) via the Format pane's data-color mapping —
  makes cross-page comparison intuitive.
- Add the four slicers (`Region`, `Category`, `Segment`, `Order Date`) to a
  shared filter pane or sync them across pages (View → Sync Slicers) so the
  story stays consistent as a user drills in.
