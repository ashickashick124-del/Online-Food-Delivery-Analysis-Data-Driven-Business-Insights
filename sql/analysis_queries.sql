USE merithi_db;

-- 1. KPIs
SELECT COUNT(*) total_orders,
       ROUND(SUM(CASE WHEN order_status='Delivered' THEN final_amount END),2) total_revenue,
       ROUND(AVG(final_amount),2) avg_order_value,
       ROUND(AVG(CASE WHEN order_status='Delivered' THEN delivery_time_min END),1) avg_delivery_min,
       ROUND(100*AVG(order_status='Cancelled'),2) cancellation_rate_pct,
       ROUND(AVG(delivery_rating),2) avg_delivery_rating,
       ROUND(100*SUM(profit_amount)/SUM(final_amount),2) profit_margin_pct
FROM orders;

-- 2. Top 10 spending customers
SELECT customer_id, ROUND(SUM(final_amount),2) spend, COUNT(*) orders
FROM orders WHERE order_status='Delivered'
GROUP BY customer_id ORDER BY spend DESC LIMIT 10;

-- 3. Age group vs average order value
SELECT age_group, ROUND(AVG(order_value),2) avg_order_value, COUNT(*) orders
FROM orders GROUP BY age_group ORDER BY age_group;

-- 4. Weekday vs weekend (per-day average)
SELECT order_day, COUNT(*)/COUNT(DISTINCT order_date) avg_orders_per_day
FROM orders GROUP BY order_day;

-- 5. Monthly revenue
SELECT order_month, ROUND(SUM(final_amount),2) revenue
FROM orders WHERE order_status='Delivered' GROUP BY order_month ORDER BY order_month;

-- 6. Discount impact on profit
SELECT CASE WHEN discount_pct=0 THEN '0%' WHEN discount_pct<10 THEN '<10%'
            WHEN discount_pct<20 THEN '10-20%' ELSE '20%+' END discount_band,
       COUNT(*) orders, ROUND(AVG(profit_margin),2) avg_margin, ROUND(SUM(profit_amount),2) profit
FROM orders GROUP BY discount_band ORDER BY MIN(discount_pct);

-- 7. Revenue by city / cuisine
SELECT city, ROUND(SUM(final_amount),2) revenue FROM orders
WHERE order_status='Delivered' GROUP BY city ORDER BY revenue DESC;
SELECT cuisine_type, ROUND(SUM(final_amount),2) revenue FROM vw_orders_flat
WHERE order_status='Delivered' GROUP BY cuisine_type ORDER BY revenue DESC;

-- 8. Avg delivery time by city; delay by distance band
SELECT city, ROUND(AVG(delivery_time_min),1) avg_min FROM orders
WHERE order_status='Delivered' GROUP BY city ORDER BY avg_min DESC;
SELECT FLOOR(distance_km/2)*2 AS dist_from_km, ROUND(AVG(delivery_time_min),1) avg_min, COUNT(*) n
FROM orders WHERE order_status='Delivered' GROUP BY dist_from_km ORDER BY dist_from_km;

-- 9. Delivery rating vs delivery time
SELECT delivery_performance, ROUND(AVG(delivery_rating),2) avg_rating, COUNT(*) n
FROM orders WHERE order_status='Delivered' GROUP BY delivery_performance;

-- 10. Top-rated restaurants (min 50 orders) and cancellation rate per restaurant
SELECT r.restaurant_name, r.cuisine_type, ROUND(AVG(r.restaurant_rating),2) rating, COUNT(*) orders,
       ROUND(100*AVG(o.order_status='Cancelled'),2) cancel_rate_pct
FROM orders o JOIN restaurants r USING (restaurant_id)
GROUP BY r.restaurant_id, r.restaurant_name, r.cuisine_type
HAVING orders >= 50 ORDER BY rating DESC, orders DESC LIMIT 10;

-- 11. Peak hour demand, payment preference, cancellation reasons
SELECT order_hour, COUNT(*) orders FROM orders GROUP BY order_hour ORDER BY order_hour;
SELECT payment_mode, COUNT(*) orders, ROUND(100*COUNT(*)/SUM(COUNT(*)) OVER (),2) share_pct
FROM orders GROUP BY payment_mode ORDER BY orders DESC;
SELECT cancellation_reason, COUNT(*) n FROM orders WHERE order_status='Cancelled'
GROUP BY cancellation_reason ORDER BY n DESC;
