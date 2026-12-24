-- Traffic that looks automated, by day: first sessions that opened the page of the YouTube Twill Sandwich Cap Black.
-- The rule uses only what happened before the cart, so it does not select on the outcome. It applies up to 15 December, when the pattern stops.
SELECT s.day, COUNT(*) AS cap_first_sessions, COUNTIF(REGEXP_CONTAINS(steps, 'K')) AS with_checkout,
  COUNTIF(REGEXP_CONTAINS(steps, 'P')) AS with_payment, COUNTIF(REGEXP_CONTAINS(steps, 'O')) AS with_purchase,
  COUNT(DISTINCT steps) AS different_paths, COUNTIF(LENGTH(steps) > 80) AS paths_over_80_steps,
  ANY_VALUE(t.first_sessions) AS all_first_sessions, ANY_VALUE(t.checkouts) AS all_first_sessions_with_checkout
FROM ga4_growth.sessions AS s
JOIN (SELECT DISTINCT user_key, session_id FROM ga4_growth.session_products WHERE product = 'YouTube Twill Sandwich Cap Black' AND viewed) USING (user_key,
  session_id)
JOIN (SELECT day, COUNT(*) AS first_sessions,
  COUNTIF(steps LIKE '%K%') AS checkouts FROM ga4_growth.sessions WHERE session_number = 1 GROUP BY day) AS t ON t.day = s.day
WHERE session_number = 1
GROUP BY s.day ORDER BY s.day;
