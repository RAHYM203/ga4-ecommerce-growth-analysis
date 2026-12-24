-- Main session funnel, 26 Nov 2020 to 25 Jan 2021, without the traffic that looks automated (sql/47). Same steps as definition 1 in sql/50.
-- Letters in steps, in time order (sql/41_table_sessions.sql): V product page view, A add_to_cart, B basket page view, K begin_checkout, P add_payment_info, O purchase.
-- 'V.*[AB].*K' therefore means: a product view, later a cart signal, later a checkout.
SELECT
  IF(session_number = 1, 'new', 'returning') AS visitor,
  COUNT(*) AS sessions,
  COUNTIF(REGEXP_CONTAINS(steps, 'V')) AS product_view,
  COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB]')) AS cart,
  COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB].*K')) AS checkout,
  COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB].*K.*P')) AS payment,
  COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB].*K.*P.*O')) AS purchase,
  COUNTIF(REGEXP_CONTAINS(steps, 'O')) AS all_purchase_sessions
FROM ga4_growth.sessions
WHERE day BETWEEN '20201126' AND '20210125'
  AND user_key NOT IN (SELECT user_key FROM ga4_growth.scripted_users)
GROUP BY visitor
ORDER BY visitor;
