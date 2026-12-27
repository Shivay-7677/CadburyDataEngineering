-- =====================================================================
-- analytics_queries.sql
-- 25 MySQL analytics queries. Run them in MySQL Workbench AFTER the
-- ETL pipeline has loaded the tables (python main.py).
--
-- Revenue = net_amount (amount after discount) from consolidated_sales.
-- =====================================================================

USE cadbury_data_engineering_db;

-- 1. Retrieve all active products                                  [WHERE]
SELECT *
FROM products
WHERE status = 'Active';

-- 2. Retrieve all active retailers                                 [WHERE]
SELECT *
FROM retailers
WHERE status = 'Active';

-- 3. Products with selling price greater than Rs 100               [WHERE, ORDER BY]
SELECT product_id, product_name, selling_price
FROM products
WHERE selling_price > 100
ORDER BY selling_price DESC;

-- 4. Sales transactions within a date range                        [BETWEEN]
--    (change the two dates to the range you want)
SELECT *
FROM sales
WHERE sales_date BETWEEN '2026-01-01' AND '2026-03-31'
ORDER BY sales_date;

-- 5. Products belonging to the Chocolate category                  [LIKE]
--    LIKE '%Chocolate%' also matches 'Dark Chocolate'
SELECT product_id, product_name, category
FROM products
WHERE category LIKE '%Chocolate%';

-- 6. Distinct product categories                                   [DISTINCT]
SELECT DISTINCT category
FROM products
ORDER BY category;

-- 7. Total sales revenue                                           [SUM]
SELECT ROUND(SUM(net_amount), 2) AS total_revenue
FROM consolidated_sales;

-- 8. Average transaction value                                     [AVG]
SELECT ROUND(AVG(net_amount), 2) AS average_transaction_value
FROM consolidated_sales;

-- 9. Maximum and minimum transaction values                        [MAX, MIN]
SELECT MAX(net_amount) AS highest_transaction,
       MIN(net_amount) AS lowest_transaction
FROM consolidated_sales;

-- 10. Product-wise quantity sold                                   [GROUP BY]
SELECT product_id, product_name, SUM(quantity) AS total_quantity
FROM consolidated_sales
GROUP BY product_id, product_name
ORDER BY total_quantity DESC;

-- 11. Category-wise revenue                                        [GROUP BY]
SELECT category, ROUND(SUM(net_amount), 2) AS revenue
FROM consolidated_sales
GROUP BY category
ORDER BY revenue DESC;

-- 12. City-wise revenue                                            [GROUP BY]
SELECT city, ROUND(SUM(net_amount), 2) AS revenue
FROM consolidated_sales
GROUP BY city
ORDER BY revenue DESC;

-- 13. Region-wise profit                                           [GROUP BY]
SELECT region, ROUND(SUM(profit), 2) AS total_profit
FROM consolidated_sales
GROUP BY region
ORDER BY total_profit DESC;

-- 14. Top 5 revenue-generating products                            [ORDER BY, LIMIT]
SELECT product_name, ROUND(SUM(net_amount), 2) AS revenue
FROM consolidated_sales
GROUP BY product_name
ORDER BY revenue DESC
LIMIT 5;

-- 15. Top 5 retailers                                              [ORDER BY, LIMIT]
SELECT retailer_id, retailer_name, ROUND(SUM(net_amount), 2) AS revenue
FROM consolidated_sales
GROUP BY retailer_id, retailer_name
ORDER BY revenue DESC
LIMIT 5;

-- 16. Retailers generating revenue greater than Rs 50,000          [HAVING]
SELECT retailer_id, retailer_name, ROUND(SUM(net_amount), 2) AS revenue
FROM consolidated_sales
GROUP BY retailer_id, retailer_name
HAVING SUM(net_amount) > 50000
ORDER BY revenue DESC;

-- 17. Products generating profit greater than Rs 10,000            [HAVING]
SELECT product_id, product_name, ROUND(SUM(profit), 2) AS total_profit
FROM consolidated_sales
GROUP BY product_id, product_name
HAVING SUM(profit) > 10000
ORDER BY total_profit DESC;

-- 18. Sales details using a three-table INNER JOIN                 [INNER JOIN]
SELECT s.sales_id, s.sales_date, p.product_name, p.category,
       r.retailer_name, r.city, s.quantity, s.unit_price, s.discount_percentage
FROM sales s
INNER JOIN products  p ON s.product_id  = p.product_id
INNER JOIN retailers r ON s.retailer_id = r.retailer_id
ORDER BY s.sales_date;

-- 19. Products without sales                                       [LEFT JOIN]
--     No matching sale -> the sales columns are NULL
SELECT p.product_id, p.product_name
FROM products p
LEFT JOIN sales s ON p.product_id = s.product_id
WHERE s.sales_id IS NULL;

-- 20. Retailers without transactions                               [SUBQUERY, NOT IN]
SELECT retailer_id, retailer_name, city
FROM retailers
WHERE retailer_id NOT IN (SELECT DISTINCT retailer_id FROM sales);

-- 21. Month-wise sales revenue                                     [DATE functions]
SELECT YEAR(sales_date)  AS sales_year,
       MONTH(sales_date) AS sales_month,
       ROUND(SUM(net_amount), 2) AS revenue
FROM consolidated_sales
GROUP BY YEAR(sales_date), MONTH(sales_date)
ORDER BY sales_year, sales_month;

-- 22. Low-stock and out-of-stock products                          [IN, CASE WHEN]
SELECT product_name, warehouse_name, closing_stock, reorder_level, stock_status,
       CASE
           WHEN closing_stock = 0 THEN 'Reorder immediately'
           ELSE 'Reorder soon'
       END AS action_needed
FROM consolidated_inventory
WHERE stock_status IN ('Low Stock', 'Out of Stock')
ORDER BY closing_stock;

-- 23. Warehouse-wise inventory value                               [GROUP BY]
SELECT warehouse_name, warehouse_city, ROUND(SUM(inventory_value), 2) AS total_value
FROM consolidated_inventory
GROUP BY warehouse_name, warehouse_city
ORDER BY total_value DESC;

-- 24. Rejected records from each source dataset (latest ETL run)   [SUBQUERY]
--     Rejected tables keep history, so we pick only the newest batch_id
SELECT source_file, COUNT(*) AS rejected_records
FROM consolidated_rejected_records
WHERE batch_id = (SELECT MAX(batch_id) FROM consolidated_rejected_records)
GROUP BY source_file;

-- 25. SQL VIEW for the consolidated sales report                   [VIEW]
CREATE OR REPLACE VIEW vw_consolidated_sales_report AS
SELECT sales_id, sales_date, product_name, category,
       retailer_name, city, state, region,
       quantity, unit_price, gross_amount, discount_amount,
       net_amount, profit, profit_margin, payment_mode, payment_status
FROM consolidated_sales;

-- Use the view like a normal table:
SELECT * FROM vw_consolidated_sales_report LIMIT 10;
