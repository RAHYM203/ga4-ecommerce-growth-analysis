-- Where people come from when they open the sign-in page, where they go next, and whether they reach the
-- information form and buy later in the session.
-- One row per session (first sign-in page view of the session). Repeated views of the sign-in page are
-- skipped. 26 Nov 2020 to 25 Jan 2021, without the traffic that looks automated.
WITH page_rows AS (
    SELECT
        FARM_FINGERPRINT(user_pseudo_id) AS user_key,
        event_timestamp AS ts,
        event_name,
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
    WHERE _TABLE_SUFFIX BETWEEN '20201126' AND '20210125' AND event_name IN ('page_view', 'purchase')
),

named_pages AS (
    SELECT
        *,
        CASE
            WHEN event_name = 'purchase' THEN 'purchase'
            WHEN path IN (
                    'basket.html',
                    'signin.html',
                    'yourinfo.html',
                    'payment.html',
                    'registersuccess.html',
                    'register.html',
                    'myaccount.html', 'forgot_password.html'
                ) THEN REPLACE(path, '.html', '')
            WHEN path IN ('', 'store.html') THEN 'home'
            ELSE 'other'
        END AS page
    FROM page_rows
    WHERE user_key NOT IN (SELECT user_key FROM ga4_growth.scripted_users)
),

session_pages AS (
    SELECT
        user_key,
        session_id,
        ARRAY_AGG(page ORDER BY ts, page) AS pages
    FROM named_pages
    GROUP BY 1, 2
),

with_signin_position AS (
    SELECT
        *,
        (
            SELECT MIN(i) FROM UNNEST(pages) AS q WITH OFFSET i
            WHERE q = 'signin'
        ) AS pos
    FROM session_pages
),

signin_visits AS (
    SELECT
        user_key,
        session_id,
        IF(pos = 0, '(session starts)', pages[OFFSET(pos - 1)]) AS page_before,
        IFNULL(
            (
                SELECT q FROM UNNEST(pages) AS q WITH OFFSET i
                WHERE i > pos AND q != 'signin'
                ORDER BY i LIMIT 1
            ),
            '(session ends)'
        ) AS page_after,
        EXISTS(
            SELECT 1 FROM UNNEST(pages) AS q WITH OFFSET i
            WHERE i > pos AND q = 'yourinfo'
        ) AS info_later,
        EXISTS(
            SELECT 1 FROM UNNEST(pages) AS q WITH OFFSET i
            WHERE i > pos AND q = 'purchase'
        ) AS purchase_later
    FROM with_signin_position
    WHERE pos IS NOT NULL
)

SELECT
    page_before,
    page_after,
    COUNT(*) AS sessions,
    COUNTIF(info_later) AS info_later,
    COUNTIF(purchase_later) AS purchase_later
FROM signin_visits
GROUP BY 1, 2
ORDER BY sessions DESC, page_before, page_after;
