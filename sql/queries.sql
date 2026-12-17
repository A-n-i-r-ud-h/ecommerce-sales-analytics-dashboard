-- E-Commerce Sales & Orders Analytics: SQL queries
-- Tables: customers, products, orders, order_items   (load the CSVs from /data)
-- Written for SQLite. MySQL notes are given where syntax differs.
-- Revenue = quantity * unit_price * (1 - discount), counted on Delivered orders only.

-- Q1. Overall KPIs
SELECT COUNT(DISTINCT o.order_id) AS delivered_orders,
       ROUND(SUM(oi.quantity*oi.unit_price*(1-oi.discount)),2) AS total_revenue,
       ROUND(SUM(oi.quantity*oi.unit_price*(1-oi.discount))/COUNT(DISTINCT o.order_id),2) AS avg_order_value
FROM orders o JOIN order_items oi ON oi.order_id=o.order_id
WHERE o.order_status='Delivered';

-- Q2. Monthly revenue and month-over-month growth (window function)
-- MySQL: use DATE_FORMAT(o.order_date,'%Y-%m') instead of SUBSTR
WITH m AS (
  SELECT SUBSTR(o.order_date,1,7) AS month,
         SUM(oi.quantity*oi.unit_price*(1-oi.discount)) AS revenue
  FROM orders o JOIN order_items oi ON oi.order_id=o.order_id
  WHERE o.order_status='Delivered' GROUP BY 1)
SELECT month, ROUND(revenue,2) AS revenue,
       ROUND((revenue-LAG(revenue) OVER (ORDER BY month))*100.0/LAG(revenue) OVER (ORDER BY month),1) AS mom_growth_pct
FROM m ORDER BY month;

-- Q3. Revenue and share by product category
SELECT p.category,
       ROUND(SUM(oi.quantity*oi.unit_price*(1-oi.discount)),2) AS revenue,
       ROUND(100.0*SUM(oi.quantity*oi.unit_price*(1-oi.discount)) /
             (SELECT SUM(i2.quantity*i2.unit_price*(1-i2.discount)) FROM order_items i2
              JOIN orders o2 ON o2.order_id=i2.order_id WHERE o2.order_status='Delivered'),1) AS revenue_share_pct
FROM order_items oi JOIN orders o ON o.order_id=oi.order_id
JOIN products p ON p.product_id=oi.product_id
WHERE o.order_status='Delivered' GROUP BY p.category ORDER BY revenue DESC;

-- Q4. Top 10 products by revenue
SELECT p.product_name, p.category,
       ROUND(SUM(oi.quantity*oi.unit_price*(1-oi.discount)),2) AS revenue
FROM order_items oi JOIN orders o ON o.order_id=oi.order_id
JOIN products p ON p.product_id=oi.product_id
WHERE o.order_status='Delivered' GROUP BY p.product_name, p.category
ORDER BY revenue DESC LIMIT 10;

-- Q5. Revenue by region and city (top 5 cities)
SELECT c.region, c.city, ROUND(SUM(oi.quantity*oi.unit_price*(1-oi.discount)),2) AS revenue
FROM order_items oi JOIN orders o ON o.order_id=oi.order_id
JOIN customers c ON c.customer_id=o.customer_id
WHERE o.order_status='Delivered' GROUP BY c.region, c.city ORDER BY revenue DESC LIMIT 5;

-- Q6. Cancellation and return rate by payment method
SELECT payment_method, COUNT(*) AS orders,
       ROUND(100.0*SUM(order_status='Cancelled')/COUNT(*),2) AS cancel_rate_pct,
       ROUND(100.0*SUM(order_status='Returned')/COUNT(*),2) AS return_rate_pct
FROM orders GROUP BY payment_method ORDER BY cancel_rate_pct DESC;

-- Q7. Repeat customers: share of customers with more than one order
SELECT ROUND(100.0*SUM(n>1)/COUNT(*),2) AS repeat_customer_pct
FROM (SELECT customer_id, COUNT(*) AS n FROM orders GROUP BY customer_id);

-- Q8. Customer ranking by lifetime value (top 10, using RANK)
SELECT customer_id, ltv, RANK() OVER (ORDER BY ltv DESC) AS ltv_rank
FROM (SELECT o.customer_id, SUM(oi.quantity*oi.unit_price*(1-oi.discount)) AS ltv
      FROM orders o JOIN order_items oi ON oi.order_id=o.order_id
      WHERE o.order_status='Delivered' GROUP BY o.customer_id)
ORDER BY ltv_rank LIMIT 10;
