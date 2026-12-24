-- Main session funnel, 26 Nov 2020 to 25 Jan 2021, without the traffic that looks automated (sql/47).
-- The funnel rules are in sql/48_view_funnel_sessions.sql. Same steps as definition 1 in sql/50.
SELECT
    visitor,
    COUNT(*) AS sessions,
    COUNTIF(reached_product) AS product_view,
    COUNTIF(reached_cart) AS cart,
    COUNTIF(reached_checkout) AS checkout,
    COUNTIF(reached_payment) AS payment,
    COUNTIF(reached_purchase) AS purchase,
    COUNTIF(has_purchase) AS all_purchase_sessions
FROM ga4_growth.funnel_sessions
WHERE in_funnel_period AND NOT looks_automated
GROUP BY visitor
ORDER BY visitor;
