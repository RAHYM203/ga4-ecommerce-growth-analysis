-- How many normal visitors does the rule for traffic that looks automated probably remove?
-- First sessions that opened the cap page, before and after the pattern stops on 15 December.
-- Orders: all orders of these users from 1 November to 25 January.
WITH first_sessions AS (
    SELECT
        *,
        IF(day <= '20201215', 'to 15 December', 'after 15 December') AS period
    FROM ga4_growth.funnel_sessions
    WHERE session_number = 1 AND day <= '20210125'
),

cap_views AS (
    SELECT DISTINCT
        user_key,
        session_id
    FROM ga4_growth.session_products
    WHERE product = 'YouTube Twill Sandwich Cap Black' AND viewed
),

user_orders AS (
    SELECT
        user_key,
        COUNT(*) AS orders,
        SUM(revenue) AS revenue
    FROM ga4_growth.orders
    WHERE day <= '20210125'
    GROUP BY user_key
),

cap_by_period AS (
    SELECT
        period,
        COUNT(DISTINCT day) AS days,
        COUNT(*) AS cap_first_sessions,
        COUNTIF(has_checkout) AS with_checkout,
        COUNTIF(has_payment) AS with_payment,
        COUNTIF(LENGTH(steps) > 80) AS paths_over_80_steps,
        COUNTIF(has_checkout AND NOT has_payment) AS checkout_without_payment,
        COUNTIF(NOT has_checkout) AS without_checkout,
        SUM(IFNULL(orders, 0)) AS orders,
        SUM(IFNULL(revenue, 0)) AS revenue
    FROM first_sessions
    JOIN cap_views USING (user_key, session_id)
    LEFT JOIN user_orders USING (user_key)
    GROUP BY period
),

all_by_period AS (
    SELECT
        period,
        COUNT(*) AS all_first_sessions,
        COUNTIF(reached_product) AS all_first_sessions_with_product_view
    FROM first_sessions
    GROUP BY period
)

SELECT *
FROM cap_by_period
JOIN all_by_period USING (period)
ORDER BY period DESC;
