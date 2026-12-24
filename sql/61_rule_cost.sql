-- How many normal visitors does the rule for traffic that looks automated probably remove? First sessions that opened the cap page, before and after the pattern stops on 15 December.
-- Orders: all orders of these users from 1 November to 25 January.
SELECT IF(s.day <= '20201215', 'to 15 December', 'after 15 December') AS period, COUNT(DISTINCT s.day) AS days,
  COUNT(*) AS cap_first_sessions,
  COUNTIF(steps LIKE '%K%') AS with_checkout, COUNTIF(steps LIKE '%P%') AS with_payment,
  COUNTIF(LENGTH(steps) > 80) AS paths_over_80_steps,
  COUNTIF(steps LIKE '%K%' AND steps NOT LIKE '%P%') AS checkout_without_payment,
  COUNTIF(steps NOT LIKE '%K%') AS without_checkout, SUM(IFNULL(o.orders, 0)) AS orders, SUM(IFNULL(o.revenue, 0)) AS revenue,
  ANY_VALUE(a.first_sessions) AS all_first_sessions, ANY_VALUE(a.product_views) AS all_first_sessions_with_product_view
FROM ga4_growth.sessions AS s
JOIN (SELECT DISTINCT user_key, session_id FROM ga4_growth.session_products WHERE product = 'YouTube Twill Sandwich Cap Black' AND viewed) USING (user_key,
  session_id)
JOIN (SELECT day <= '20201215' AS early, COUNT(*) AS first_sessions,
  COUNTIF(steps LIKE '%V%') AS product_views FROM ga4_growth.sessions WHERE session_number = 1 AND day <= '20210125'
  GROUP BY 1) AS a ON a.early = (s.day <= '20201215')
LEFT JOIN (SELECT user_key, COUNT(*) AS orders,
  SUM(revenue) AS revenue FROM ga4_growth.orders WHERE day <= '20210125' GROUP BY 1) AS o USING (user_key)
WHERE session_number = 1 AND s.day <= '20210125' GROUP BY 1 ORDER BY 1 DESC;
