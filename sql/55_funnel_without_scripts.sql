-- Main session funnel, 26 Nov 2020 to 25 Jan 2021, without users who made a scripted session. Same steps as definition 1 in sql/50.
WITH scripted AS (
  SELECT DISTINCT user_key FROM ga4_growth.sessions JOIN ga4_growth.session_products AS p USING (user_key, session_id)
  WHERE session_number = 1 AND sessions.day <= '20201215' AND p.product = 'YouTube Twill Sandwich Cap Black' AND p.viewed
)
SELECT IF(session_number = 1, 'new', 'returning') AS visitor, COUNT(*) AS sessions,
  COUNTIF(REGEXP_CONTAINS(steps, 'V')) AS product_view,
  COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB]')) AS cart, COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB].*K')) AS checkout,
  COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB].*K.*P')) AS payment, COUNTIF(REGEXP_CONTAINS(steps, 'V.*[AB].*K.*P.*O')) AS purchase,
    COUNTIF(REGEXP_CONTAINS(steps, 'O')) AS all_purchase_sessions
FROM ga4_growth.sessions WHERE day BETWEEN '20201126' AND '20210125' AND user_key NOT IN (SELECT user_key FROM scripted)
GROUP BY visitor ORDER BY visitor;
