-- Traffic that looks automated, by day: first sessions that opened the page of the YouTube Twill Sandwich
-- Cap Black.
-- The rule uses only what happened before the cart, so it does not select on the outcome.
-- It applies up to 15 December, when the pattern stops.
WITH first_sessions AS (
    SELECT * FROM ga4_growth.funnel_sessions
    WHERE session_number = 1
),

cap_views AS (
    SELECT DISTINCT
        user_key,
        session_id
    FROM ga4_growth.session_products
    WHERE product = 'YouTube Twill Sandwich Cap Black' AND viewed
),

cap_by_day AS (
    SELECT
        day,
        COUNT(*) AS cap_first_sessions,
        COUNTIF(has_checkout) AS with_checkout,
        COUNTIF(has_payment) AS with_payment,
        COUNTIF(has_purchase) AS with_purchase,
        COUNT(DISTINCT steps) AS different_paths,
        COUNTIF(LENGTH(steps) > 80) AS paths_over_80_steps
    FROM first_sessions
    JOIN cap_views USING (user_key, session_id)
    GROUP BY day
),

all_by_day AS (
    SELECT
        day,
        COUNT(*) AS all_first_sessions,
        COUNTIF(has_checkout) AS all_first_sessions_with_checkout
    FROM first_sessions
    GROUP BY day
)

SELECT *
FROM cap_by_day
JOIN all_by_day USING (day)
ORDER BY day;
