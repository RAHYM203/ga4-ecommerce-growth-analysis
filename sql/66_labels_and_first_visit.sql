-- Users and buyers per label, for browsers with and without a first_visit event in the period (without one = seen before, or first visit not recorded).
-- 1 Nov 2020 to 25 Jan 2021, without scripted users.
WITH scripted AS (
  SELECT DISTINCT user_key FROM ga4_growth.sessions JOIN ga4_growth.session_products AS p USING (user_key, session_id)
  WHERE session_number = 1 AND sessions.day <= '20201215' AND p.product = 'YouTube Twill Sandwich Cap Black' AND p.viewed
),
buyers AS (SELECT DISTINCT user_key FROM ga4_growth.orders WHERE day <= '20210125'),
u AS (
  SELECT channel, device, country, first_visit_day IS NOT NULL AS has_first_visit, buyers.user_key IS NOT NULL AS bought
  FROM ga4_growth.users LEFT JOIN buyers USING (user_key)
  WHERE first_day <= '20210125' AND user_key NOT IN (SELECT user_key FROM scripted)
)
SELECT label, value, has_first_visit, COUNT(*) AS users, COUNTIF(bought) AS buyers
FROM u, UNNEST([STRUCT('channel' AS label, channel AS value), ('device', device), ('country', country)])
GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;
