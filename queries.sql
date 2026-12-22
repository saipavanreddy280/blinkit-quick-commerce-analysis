
USE blinkit_ops;

-- C1: ORDERS BY CITY

SELECT
    c.city,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
GROUP BY c.city
ORDER BY c.city;


-- C2: ORDERS BY HOUR

SELECT
    order_hour,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(delivery_minutes), 2) AS avg_delivery_minutes
FROM orders
GROUP BY order_hour
ORDER BY order_hour;


-- C3: ORDERS BY CLUSTER

SELECT
    c.cluster_name,
    c.city,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
GROUP BY c.cluster_id, c.cluster_name, c.city
ORDER BY compliance_pct ASC;


-- C4: ORDERS BY CATEGORY

SELECT
    cat.category_name,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct,
    ROUND(AVG(o.delivery_minutes), 2) AS avg_delivery_minutes
FROM orders o
JOIN categories cat ON o.category_id = cat.category_id
GROUP BY cat.category_id, cat.category_name
ORDER BY compliance_pct ASC;


-- C5: THREE BOTTLENECK PATTERNS

WITH cell_stats AS (
    SELECT
        c.cluster_name,
        o.day_part,
        COUNT(*) AS orders,
        SUM(o.within_10_min) AS compliant_orders,
        100.0 * SUM(o.within_10_min) / COUNT(*) AS compliance
    FROM orders o
    JOIN dark_stores ds ON o.store_id = ds.store_id
    JOIN clusters c ON ds.cluster_id = c.cluster_id
    GROUP BY c.cluster_name, o.day_part
    HAVING COUNT(*) >= 100
),
ranked_cells AS (
    SELECT
        cluster_name,
        day_part,
        orders,
        ROUND(compliance, 1) AS compliance_pct,
        RANK() OVER (ORDER BY compliance ASC) AS rnk
    FROM cell_stats
)
SELECT
    cluster_name,
    day_part,
    orders,
    compliance_pct,
    rnk
FROM ranked_cells
WHERE rnk <= 3
ORDER BY rnk;


-- C6: WORST CLUSTER IN EACH CITY

WITH cluster_stats AS (
    SELECT
        c.city,
        c.cluster_name,
        COUNT(*) AS orders,
        100.0 * SUM(o.within_10_min) / COUNT(*) AS compliance
    FROM orders o
    JOIN dark_stores ds ON o.store_id = ds.store_id
    JOIN clusters c ON ds.cluster_id = c.cluster_id
    GROUP BY c.city, c.cluster_id, c.cluster_name
),
ranked_clusters AS (
    SELECT
        city,
        cluster_name,
        orders,
        ROUND(compliance, 1) AS compliance_pct,
        RANK() OVER (
            PARTITION BY city
            ORDER BY compliance ASC
        ) AS rnk
    FROM cluster_stats
)
SELECT
    city,
    cluster_name,
    orders,
    compliance_pct
FROM ranked_clusters
WHERE rnk = 1
ORDER BY city;


-- C7: STORES FAR BELOW NETWORK COMPLIANCE

WITH store_stats AS (
    SELECT
        ds.store_id,
        ds.store_name,
        COUNT(*) AS orders,
        100.0 * SUM(o.within_10_min) / COUNT(*) AS compliance
    FROM orders o
    JOIN dark_stores ds ON o.store_id = ds.store_id
    GROUP BY ds.store_id, ds.store_name
)
SELECT
    store_id,
    store_name,
    orders,
    ROUND(compliance, 1) AS compliance_pct
FROM store_stats
WHERE compliance < (
    SELECT 100.0 * SUM(within_10_min) / COUNT(*)
    FROM orders
) - 20
ORDER BY compliance ASC;


-- C8: WEEKLY TREND BY CITY

SELECT
    c.city,
    o.order_week,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
GROUP BY c.city, o.order_week
ORDER BY c.city, o.order_week;


-- C9: TOP THREE CELLS WITH MOST LATE ORDERS

SELECT
    c.cluster_name,
    o.day_part,
    COUNT(*) AS late_orders,
    SUM(o.order_value_inr) AS late_order_value_inr
FROM orders o
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
WHERE o.delivery_minutes > 10
GROUP BY c.cluster_name, o.day_part
ORDER BY late_orders DESC
LIMIT 3;


-- C9b: TOTAL LATE ORDERS

SELECT
    COUNT(*) AS total_late_orders
FROM orders
WHERE delivery_minutes > 10;


-- C10(a): DISTINCT COUNTS FOR SELECTIVITY

SELECT
    COUNT(*) AS total_orders,
    COUNT(DISTINCT order_id) AS distinct_order_id,
    COUNT(DISTINCT store_id) AS distinct_store_id,
    COUNT(DISTINCT category_id) AS distinct_category_id,
    COUNT(DISTINCT order_hour) AS distinct_order_hour,
    COUNT(DISTINCT day_part) AS distinct_day_part
FROM orders;


-- C10(b): CREATE COMPOSITE INDEX

CREATE INDEX idx_orders_store_hour
ON orders (store_id, order_hour);


-- C10(b): CHECK THE INDEX

SHOW INDEX FROM orders
WHERE Key_name = 'idx_orders_store_hour';


-- C10(c): TEST THE THREE FILTERS

SELECT *
FROM orders
WHERE store_id = 5;

SELECT *
FROM orders
WHERE store_id = 5 AND order_hour = 19;

SELECT *
FROM orders
WHERE order_hour = 19;


-- D1-H2: FRESH PRODUCE VS OTHER CATEGORIES
-- Excluding Koramangala-HSR Afternoon

SELECT
    CASE
        WHEN cat.category_name = 'Fresh Produce'
            THEN 'Fresh Produce'
        ELSE 'All other categories'
    END AS category_group,
    COUNT(*) AS orders,
    ROUND(100.0 * SUM(o.within_10_min) / COUNT(*), 1) AS compliance_pct
FROM orders o
JOIN categories cat ON o.category_id = cat.category_id
JOIN dark_stores ds ON o.store_id = ds.store_id
JOIN clusters c ON ds.cluster_id = c.cluster_id
WHERE NOT (
    c.cluster_name = 'Koramangala-HSR'
    AND o.day_part = 'Afternoon'
)
GROUP BY
    CASE
        WHEN cat.category_name = 'Fresh Produce'
            THEN 'Fresh Produce'
        ELSE 'All other categories'
    END
ORDER BY category_group;
