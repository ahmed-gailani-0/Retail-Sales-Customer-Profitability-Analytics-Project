-- =====================================================================
-- retail_analysis.sql
-- Retail Sales & Customer Profitability Analytics
-- SQL business-analysis layer (SQLite dialect; portable to Postgres/MySQL
-- with minor syntax changes noted inline)
-- Table: Orders  (loaded from Sample-Superstore.csv)
-- =====================================================================

-- ---------------------------------------------------------------------
-- 0. Table structure (for reference / recreating the table elsewhere)
-- ---------------------------------------------------------------------
-- CREATE TABLE Orders (
--     "Row ID"        INTEGER PRIMARY KEY,
--     "Order ID"       TEXT,
--     "Order Date"     DATE,
--     "Ship Date"      DATE,
--     "Ship Mode"      TEXT,
--     "Customer ID"    TEXT,
--     "Customer Name"  TEXT,
--     "Segment"        TEXT,
--     "Country"        TEXT,
--     "City"           TEXT,
--     "State"          TEXT,
--     "Region"         TEXT,
--     "Product ID"     TEXT,
--     "Category"       TEXT,
--     "Sub-Category"   TEXT,
--     "Product Name"   TEXT,
--     "Sales"          REAL,
--     "Quantity"       INTEGER,
--     "Discount"       REAL,
--     "Profit"         REAL
-- );

-- ---------------------------------------------------------------------
-- 1. Executive KPIs
-- ---------------------------------------------------------------------
SELECT
    COUNT(*)                                   AS Transactions,
    COUNT(DISTINCT "Order ID")                 AS Orders,
    COUNT(DISTINCT "Customer ID")              AS Customers,
    ROUND(SUM(Sales), 2)                       AS Total_Sales,
    ROUND(SUM(Profit), 2)                      AS Total_Profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2) AS Overall_Margin_Pct,
    ROUND(SUM(Sales) * 1.0 / COUNT(DISTINCT "Order ID"), 2) AS Avg_Order_Value
FROM Orders;

-- ---------------------------------------------------------------------
-- 2. Revenue by category
-- ---------------------------------------------------------------------
SELECT
    Category,
    ROUND(SUM(Sales), 2) AS Total_Sales
FROM Orders
GROUP BY Category
ORDER BY Total_Sales DESC;

-- ---------------------------------------------------------------------
-- 3. Profitability by category
-- ---------------------------------------------------------------------
SELECT
    Category,
    ROUND(SUM(Sales), 2)                       AS Revenue,
    ROUND(SUM(Profit), 2)                      AS Profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2) AS Profit_Margin
FROM Orders
GROUP BY Category
ORDER BY Profit DESC;

-- ---------------------------------------------------------------------
-- 4. Sub-category profitability (drill-down under Furniture / low-margin flag)
-- ---------------------------------------------------------------------
SELECT
    Category,
    "Sub-Category",
    ROUND(SUM(Sales), 2)                       AS Revenue,
    ROUND(SUM(Profit), 2)                      AS Profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2) AS Profit_Margin
FROM Orders
GROUP BY Category, "Sub-Category"
ORDER BY Profit_Margin ASC;

-- ---------------------------------------------------------------------
-- 5. Regional performance
-- ---------------------------------------------------------------------
SELECT
    Region,
    ROUND(SUM(Sales), 2)  AS Revenue,
    ROUND(SUM(Profit), 2) AS Profit,
    ROUND(SUM(Profit) * 100.0 / SUM(Sales), 2) AS Profit_Margin
FROM Orders
GROUP BY Region
ORDER BY Profit DESC;

-- ---------------------------------------------------------------------
-- 6. Top 10 customers by revenue
-- ---------------------------------------------------------------------
SELECT
    "Customer Name",
    ROUND(SUM(Sales), 2) AS Total_Sales
FROM Orders
GROUP BY "Customer Name"
ORDER BY Total_Sales DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- 7. Top 10 customers by profit
-- ---------------------------------------------------------------------
SELECT
    "Customer Name",
    ROUND(SUM(Profit), 2) AS Total_Profit
FROM Orders
GROUP BY "Customer Name"
ORDER BY Total_Profit DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- 8. Top products by sales
-- ---------------------------------------------------------------------
SELECT
    "Product Name",
    Category,
    ROUND(SUM(Sales), 2) AS Total_Sales
FROM Orders
GROUP BY "Product Name", Category
ORDER BY Total_Sales DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- 9. Top products by profit
-- ---------------------------------------------------------------------
SELECT
    "Product Name",
    Category,
    ROUND(SUM(Profit), 2) AS Total_Profit
FROM Orders
GROUP BY "Product Name", Category
ORDER BY Total_Profit DESC
LIMIT 10;

-- ---------------------------------------------------------------------
-- 10. Monthly sales trend
-- ---------------------------------------------------------------------
SELECT
    strftime('%Y-%m', "Order Date") AS Order_Month,
    ROUND(SUM(Sales), 2)  AS Total_Sales,
    ROUND(SUM(Profit), 2) AS Total_Profit
FROM Orders
GROUP BY Order_Month
ORDER BY Order_Month;

-- ---------------------------------------------------------------------
-- 11. Year-over-year performance
-- ---------------------------------------------------------------------
WITH yearly AS (
    SELECT
        CAST(strftime('%Y', "Order Date") AS INTEGER) AS Order_Year,
        SUM(Sales)  AS Sales,
        SUM(Profit) AS Profit
    FROM Orders
    GROUP BY Order_Year
)
SELECT
    Order_Year,
    ROUND(Sales, 2)  AS Sales,
    ROUND(Profit, 2) AS Profit,
    ROUND(
        (Sales - LAG(Sales) OVER (ORDER BY Order_Year)) * 100.0
        / LAG(Sales) OVER (ORDER BY Order_Year), 2
    ) AS Sales_YoY_Pct,
    ROUND(
        (Profit - LAG(Profit) OVER (ORDER BY Order_Year)) * 100.0
        / LAG(Profit) OVER (ORDER BY Order_Year), 2
    ) AS Profit_YoY_Pct
FROM yearly
ORDER BY Order_Year;

-- ---------------------------------------------------------------------
-- 12. Discount vs. profit analysis (banded)
-- ---------------------------------------------------------------------
SELECT
    CASE
        WHEN Discount = 0        THEN '0%'
        WHEN Discount <= 0.10    THEN '1-10%'
        WHEN Discount <= 0.20    THEN '11-20%'
        WHEN Discount <= 0.30    THEN '21-30%'
        WHEN Discount <= 0.50    THEN '31-50%'
        ELSE '51%+'
    END AS Discount_Band,
    ROUND(SUM(Sales), 2)                       AS Total_Sales,
    ROUND(SUM(Profit), 2)                      AS Total_Profit,
    ROUND(AVG(Profit / NULLIF(Sales, 0)) * 100, 2) AS Avg_Margin_Pct
FROM Orders
GROUP BY Discount_Band
ORDER BY MIN(Discount);

-- ---------------------------------------------------------------------
-- 13. Products/sub-categories with strong sales but weak profitability
--     (flag: above-median sales, below 5% margin)
-- ---------------------------------------------------------------------
WITH sub_cat AS (
    SELECT
        Category,
        "Sub-Category",
        SUM(Sales)  AS Sales,
        SUM(Profit) AS Profit
    FROM Orders
    GROUP BY Category, "Sub-Category"
),
median_sales AS (
    SELECT AVG(Sales) AS med_sales FROM (
        SELECT Sales FROM sub_cat ORDER BY Sales
        LIMIT 2 - (SELECT COUNT(*) FROM sub_cat) % 2
        OFFSET (SELECT (COUNT(*) - 1) / 2 FROM sub_cat)
    )
)
SELECT
    s.Category,
    s."Sub-Category",
    ROUND(s.Sales, 2)  AS Sales,
    ROUND(s.Profit, 2) AS Profit,
    ROUND(s.Profit * 100.0 / s.Sales, 2) AS Margin_Pct
FROM sub_cat s, median_sales m
WHERE s.Sales > m.med_sales
  AND (s.Profit * 100.0 / s.Sales) < 5
ORDER BY s.Sales DESC;

-- ---------------------------------------------------------------------
-- 14. Customer segment performance
-- ---------------------------------------------------------------------
SELECT
    Segment,
    COUNT(DISTINCT "Order ID")                              AS Orders,
    ROUND(SUM(Sales), 2)                                    AS Revenue,
    ROUND(SUM(Profit), 2)                                   AS Profit,
    ROUND(SUM(Sales) * 1.0 / COUNT(DISTINCT "Order ID"), 2) AS Avg_Order_Value
FROM Orders
GROUP BY Segment
ORDER BY Revenue DESC;

-- ---------------------------------------------------------------------
-- 15. Repeat customers (customers with more than 1 order)
-- ---------------------------------------------------------------------
SELECT
    "Customer Name",
    COUNT(DISTINCT "Order ID") AS Order_Count,
    ROUND(SUM(Sales), 2)       AS Total_Sales
FROM Orders
GROUP BY "Customer Name"
HAVING COUNT(DISTINCT "Order ID") > 1
ORDER BY Order_Count DESC, Total_Sales DESC
LIMIT 15;
