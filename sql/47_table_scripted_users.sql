-- One row per user left out of the analysis: traffic that looks automated (docs/data_quality.md, problem 10).
-- Rule: the first session, up to 15 December, opened the page of the YouTube Twill Sandwich Cap Black. It
-- does not look at cart, checkout or purchase.
CREATE OR REPLACE TABLE ga4_growth.scripted_users AS
SELECT DISTINCT user_key
FROM ga4_growth.sessions AS s
JOIN ga4_growth.session_products AS p USING (user_key, session_id)
WHERE session_number = 1
    AND s.day <= '20201215'
    AND p.product = 'YouTube Twill Sandwich Cap Black' AND p.viewed;
