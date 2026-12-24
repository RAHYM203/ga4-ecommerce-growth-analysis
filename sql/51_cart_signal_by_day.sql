-- Daily buying sessions with each cart signal.
-- Used to choose the cart start day and to test the basket page as a cart signal.
SELECT
    day,
    COUNTIF(has_add_to_cart) AS add_to_cart_sessions,
    COUNTIF(has_basket_page) AS basket_sessions,
    COUNTIF(has_purchase) AS purchase_sessions,
    COUNTIF(has_purchase AND has_add_to_cart) AS purchase_with_add_to_cart,
    COUNTIF(has_purchase AND has_basket_page) AS purchase_with_basket
FROM ga4_growth.funnel_sessions
GROUP BY day
ORDER BY day;
