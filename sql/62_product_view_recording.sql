-- Sessions with a product page address, with and without a recorded product view (view_item without items).
-- 26 Nov 2020 to 25 Jan 2021, without the traffic that looks automated. dino_page: the session opened the page of the Google Dino Game Tee.
WITH p AS (
  SELECT user_key, session_id, LOGICAL_OR(path LIKE '%/Google+Dino+Game+Tee') AS dino_page,
    LOGICAL_OR(landing) AS landed_on_product_page, LOGICAL_AND(only_address) AS opened_nothing_else,
    MAX(engagement_events) AS engagement_events
  FROM ga4_growth.product_pages GROUP BY 1, 2
)
SELECT REGEXP_CONTAINS(steps, 'V') AS view_recorded, dino_page, COUNT(*) AS sessions, COUNT(DISTINCT user_key) AS users,
  COUNTIF(landed_on_product_page) AS landed_on_product_page, COUNTIF(opened_nothing_else) AS opened_nothing_else,
  COUNTIF(session_number = 1) AS new_sessions, COUNTIF(has_gclid) AS with_click_id,
  ROUND(AVG(engagement_events), 2) AS average_engagement_events, COUNTIF(REGEXP_CONTAINS(steps, '[VW].*[AB]')) AS cart,
  COUNTIF(REGEXP_CONTAINS(steps, 'O')) AS buying_sessions
FROM p JOIN ga4_growth.sessions USING (user_key, session_id)
WHERE sessions.day BETWEEN '20201126' AND '20210125' AND user_key NOT IN (SELECT user_key FROM ga4_growth.scripted_users)
GROUP BY 1, 2 ORDER BY 1, 2;
