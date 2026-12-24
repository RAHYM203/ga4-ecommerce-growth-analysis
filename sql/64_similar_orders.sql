-- Orders with a different ID but the same user and amount as that user's previous order of this amount, at
-- most 30 minutes later. 1 Nov 2020 to 25 Jan 2021.
WITH orders_checked AS (
    SELECT
        *,
        ts - LAG(ts) OVER (PARTITION BY user_key, CAST(revenue AS STRING) ORDER BY ts) <= 30 * 60 * 1000000 AS similar
    FROM ga4_growth.orders
    WHERE day <= '20210125'
)

SELECT
    COUNT(*) AS orders,
    SUM(revenue) AS revenue,
    COUNTIF(similar) AS similar_orders,
    SUM(IF(similar, revenue, 0)) AS similar_revenue,
    COUNT(DISTINCT IF(similar, user_key, NULL)) AS similar_users
FROM orders_checked;
