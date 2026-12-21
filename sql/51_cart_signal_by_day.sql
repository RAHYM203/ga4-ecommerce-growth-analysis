-- Daily buying sessions with each cart signal. Used to choose the cart start day and to test the basket page as a cart signal.
SELECT day, COUNTIF(steps LIKE '%A%') AS add_to_cart_sessions, COUNTIF(steps LIKE '%B%') AS basket_sessions,
  COUNTIF(steps LIKE '%O%') AS purchase_sessions,
  COUNTIF(steps LIKE '%O%' AND steps LIKE '%A%') AS purchase_with_add_to_cart,
    COUNTIF(steps LIKE '%O%' AND steps LIKE '%B%') AS purchase_with_basket
FROM ga4_growth.sessions GROUP BY day ORDER BY day;
