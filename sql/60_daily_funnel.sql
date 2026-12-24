-- Daily counts for the dashboard and for the comparison with and without the traffic that looks automated,
-- 1 Nov 2020 to 25 Jan 2021. Orders and revenue are dated by the session they belong to.
-- Cart steps are only reliable from 26 November.
WITH session_orders AS (
    SELECT
        user_key,
        session_id,
        COUNT(*) AS orders,
        SUM(revenue) AS revenue
    FROM ga4_growth.orders
    WHERE day <= '20210125'
    GROUP BY user_key, session_id
)

SELECT
    day,
    visitor,
    looks_automated AS scripted,
    COUNT(*) AS sessions,
    COUNTIF(reached_product) AS product_view,
    COUNTIF(reached_cart) AS cart,
    COUNTIF(reached_checkout) AS checkout,
    COUNTIF(reached_payment) AS payment,
    COUNTIF(reached_purchase) AS purchase,
    COUNTIF(has_purchase) AS buying_sessions,
    SUM(IFNULL(orders, 0)) AS orders,
    SUM(IFNULL(revenue, 0)) AS revenue
FROM ga4_growth.funnel_sessions
LEFT JOIN session_orders USING (user_key, session_id)
WHERE day <= '20210125'
GROUP BY day, visitor, scripted
ORDER BY day, visitor, scripted;
