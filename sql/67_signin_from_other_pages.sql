-- How often does an ordinary page view lead directly to the sign-in page? Used to estimate how many sign-in
-- views after the basket are not checkout attempts.
-- Page views up to the first sign-in page view of the session (all page views if there is none).
-- 26 Nov 2020 to 25 Jan 2021, without the traffic that looks automated.
WITH page_rows AS (
    SELECT
        FARM_FINGERPRINT(user_pseudo_id) AS user_key,
        event_timestamp AS ts,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS session_id,
        (
            SELECT REGEXP_REPLACE(REGEXP_EXTRACT(value.string_value, r'^https?://[^/]+/?([^?#]*)'), r'/$', '')
            FROM UNNEST(event_params)
            WHERE key = 'page_location'
        ) AS path
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201126' AND '20210125' AND event_name = 'page_view'
),

named_pages AS (
    SELECT
        user_key,
        session_id,
        ts,
        CASE
            WHEN path = 'signin.html' THEN 'signin'
            WHEN path = 'basket.html' THEN 'basket'
            WHEN path IN ('', 'store.html') THEN 'home'
            WHEN path IN (
                    'yourinfo.html',
                    'payment.html',
                    'registersuccess.html',
                    'register.html',
                    'myaccount.html',
                    'forgot_password.html'
                )
                THEN 'account or checkout'
            ELSE 'other'
        END AS page
    FROM page_rows
    WHERE user_key NOT IN (SELECT user_key FROM ga4_growth.scripted_users)
),

with_next_page AS (
    SELECT
        *,
        LEAD(page) OVER w AS next_page,
        COUNTIF(page = 'signin') OVER (w ROWS UNBOUNDED PRECEDING) AS signins_so_far
    FROM named_pages WINDOW w AS (PARTITION BY user_key, session_id ORDER BY ts, page)
)

SELECT
    page,
    COUNT(*) AS page_views,
    COUNTIF(next_page = 'signin') AS next_is_signin
FROM with_next_page
WHERE signins_so_far = 0
GROUP BY page
ORDER BY page;
