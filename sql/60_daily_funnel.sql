-- Daily counts for the dashboard and for the comparison with and without scripted users, 1 Nov 2020 to 25 Jan 2021.
-- Orders and revenue are dated by the session they belong to. Cart steps are only reliable from 26 November.
WITH scripted AS (
  SELECT DISTINCT user_key FROM ga4_growth.sessions JOIN ga4_growth.session_products AS p USING (user_key, session_id)
  WHERE session_number = 1 AND sessions.day <= '20201215' AND p.product = 'YouTube Twill Sandwich Cap Black' AND p.viewed
),
o AS (SELECT user_key, session_id, COUNT(*) AS orders,
  SUM(revenue) AS revenue FROM ga4_growth.orders WHERE day <= '20210125' GROUP BY 1, 2)
SELECT day, IF(session_number = 1, 'new', 'returning') AS visitor, user_key IN (SELECT user_key FROM scripted) AS scripted,
  COUNT(*) AS sessions,
  COUNTIF(REGEXP_CONTAINS(steps, 'V')) AS product_view, COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB]')) AS cart,
    COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB].*K')) AS checkout,
  COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB].*K.*P')) AS payment, COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB].*K.*P.*O')) AS purchase,
    COUNTIF(REGEXP_CONTAINS(steps, 'O')) AS buying_sessions,
  SUM(IFNULL(orders, 0)) AS orders, SUM(IFNULL(revenue, 0)) AS revenue
FROM ga4_growth.sessions LEFT JOIN o USING (user_key, session_id)
WHERE day BETWEEN '20201101' AND '20210125'
GROUP BY day, visitor, scripted ORDER BY day, visitor, scripted;
