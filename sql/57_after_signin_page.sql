-- What people see right after the sign-in page: the next page view of the same session.
-- 26 Nov 2020 to 25 Jan 2021.
-- Also the page titles of the sign-in page, to learn what the page offers. The traffic that looks automated
-- is left out.
WITH page_rows AS (
    SELECT
        FARM_FINGERPRINT(user_pseudo_id) AS user_key,
        event_timestamp AS ts,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS session_id,
        (
            SELECT REGEXP_REPLACE(REGEXP_EXTRACT(value.string_value, r'^https?://([^?#]*)'), r'/$', '')
            FROM UNNEST(event_params)
            WHERE key = 'page_location'
        ) AS page,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'page_title'
        ) AS title
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201126' AND '20210125' AND event_name = 'page_view'
),

with_next_page AS (
    SELECT
        *,
        LEAD(page) OVER w AS next_page,
        LEAD(title) OVER w AS next_title
    FROM page_rows
    WHERE user_key NOT IN (SELECT user_key FROM ga4_growth.scripted_users) WINDOW
        w AS (PARTITION BY user_key, session_id ORDER BY ts, page)
)

SELECT
    title,
    IFNULL(next_page, '(session ends)') AS next_page,
    MIN(next_title) AS next_title,
    COUNT(*) AS page_views,
    COUNT(DISTINCT user_key) AS users
FROM with_next_page
WHERE page LIKE '%signin.html'
GROUP BY 1, 2
ORDER BY page_views DESC, title, next_page LIMIT 60;
