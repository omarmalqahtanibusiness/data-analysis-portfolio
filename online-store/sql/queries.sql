-- Online store analysis queries (SQLite)
-- Tables: sales, returns
-- Columns: invoice, stock_code, description, quantity, invoice_date, price_sar, customer_id, country, revenue_sar
-- In returns, quantity and revenue_sar are negative.

-- Q0 KPI: revenue, orders, average order value, customers, profit (40% margin)
SELECT
    ROUND(SUM(revenue_sar), 2)                              AS revenue_sar,
    COUNT(DISTINCT invoice)                                 AS orders,
    ROUND(SUM(revenue_sar) / COUNT(DISTINCT invoice), 2)    AS aov_sar,
    COUNT(DISTINCT customer_id)                             AS customers,
    ROUND(SUM(revenue_sar) * 0.40, 2)                       AS profit_sar
FROM sales;

-- Q1 Pareto: revenue by product with rank and running cumulative share
WITH p AS (
    SELECT stock_code,
           MAX(description)  AS description,
           SUM(revenue_sar)  AS revenue_sar
    FROM sales
    GROUP BY stock_code
)
SELECT
    ROW_NUMBER() OVER (ORDER BY revenue_sar DESC, stock_code) AS rank,
    stock_code,
    description,
    ROUND(revenue_sar, 2) AS revenue_sar,
    ROUND(100.0 * SUM(revenue_sar) OVER (ORDER BY revenue_sar DESC, stock_code
                                         ROWS UNBOUNDED PRECEDING)
          / SUM(revenue_sar) OVER (), 2) AS cum_share_pct
FROM p
ORDER BY rank;

-- Q4a Returns: total value and share of sales
SELECT
    ROUND(-SUM(revenue_sar), 2)                                         AS returns_sar,
    (SELECT ROUND(SUM(revenue_sar), 2) FROM sales)                      AS sales_sar,
    ROUND(100.0 * -SUM(revenue_sar) / (SELECT SUM(revenue_sar) FROM sales), 2) AS returns_pct_of_sales,
    COUNT(DISTINCT invoice)                                             AS return_invoices
FROM returns;

-- Q4b Top 5 returned products by value
SELECT
    stock_code,
    MAX(description)             AS description,
    -SUM(quantity)               AS units_returned,
    ROUND(-SUM(revenue_sar), 2)  AS returned_sar
FROM returns
GROUP BY stock_code
ORDER BY returned_sar DESC
LIMIT 5;

-- Q5a Revenue and orders by month
SELECT
    strftime('%Y-%m', invoice_date)  AS month,
    ROUND(SUM(revenue_sar), 2)       AS revenue_sar,
    COUNT(DISTINCT invoice)          AS orders
FROM sales
GROUP BY month
ORDER BY month;

-- Q5b Revenue and orders by weekday (0 = Sunday)
SELECT
    CAST(strftime('%w', invoice_date) AS INTEGER) AS weekday_num,
    CASE strftime('%w', invoice_date)
        WHEN '0' THEN 'Sun' WHEN '1' THEN 'Mon' WHEN '2' THEN 'Tue'
        WHEN '3' THEN 'Wed' WHEN '4' THEN 'Thu' WHEN '5' THEN 'Fri'
        ELSE 'Sat' END               AS weekday,
    ROUND(SUM(revenue_sar), 2)       AS revenue_sar,
    COUNT(DISTINCT invoice)          AS orders
FROM sales
GROUP BY weekday_num
ORDER BY weekday_num;

-- Q5c Revenue and orders by hour of day
SELECT
    CAST(strftime('%H', invoice_date) AS INTEGER) AS hour,
    ROUND(SUM(revenue_sar), 2)       AS revenue_sar,
    COUNT(DISTINCT invoice)          AS orders
FROM sales
GROUP BY hour
ORDER BY hour;
