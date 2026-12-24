-- Page path through checkout, one row per pattern of pages:
-- B basket, S sign-in, Y your information, P payment, R review, C order completed.
-- Repeats of a page are kept in order. 26 Nov 2020 to 25 Jan 2021, without the traffic that looks automated.
WITH page_rows AS (
    SELECT
        FARM_FINGERPRINT(user_pseudo_id) AS user_key,
        event_timestamp AS ts,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS session_id,
        (
            SELECT
                REGEXP_EXTRACT(
                    value.string_value, r'(basket|signin|yourinfo|payment|revieworder|ordercompleted)\.html'
                )
            FROM UNNEST(event_params)
            WHERE key = 'page_location'
        ) AS page
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201125' AND '20210131' AND event_name = 'page_view'
),

session_pages AS (
    SELECT
        user_key,
        session_id,
        STRING_AGG(
            CASE page
                WHEN 'basket' THEN 'B'
                WHEN 'signin' THEN 'S'
                WHEN 'yourinfo' THEN 'Y'
                WHEN 'payment' THEN 'P'
                WHEN 'revieworder' THEN 'R'
                ELSE 'C'
            END, ''
            ORDER BY ts, STRPOS('basket signin yourinfo payment revieworder ordercompleted', page)
        ) AS pages
    FROM page_rows
    WHERE page IS NOT NULL
    GROUP BY user_key, session_id
)

SELECT
    IF(session_number = 1, 'new', 'returning') AS visitor,
    REGEXP_CONTAINS(pages, 'B') AS basket,
    REGEXP_CONTAINS(pages, 'B.*S') AS basket_then_signin,
    REGEXP_CONTAINS(pages, 'B.*Y') AS basket_then_info,
    REGEXP_CONTAINS(pages, 'B.*S.*Y') AS signin_then_info,
    REGEXP_CONTAINS(pages, 'B.*Y.*P') AS then_payment,
    REGEXP_CONTAINS(pages, 'B.*Y.*P.*R') AS then_review,
    REGEXP_CONTAINS(pages, 'B.*Y.*P.*R.*C') AS then_completed,
    COUNT(*) AS sessions,
    COUNT(DISTINCT user_key) AS users
FROM session_pages
JOIN ga4_growth.sessions USING (user_key, session_id)
WHERE day BETWEEN '20201126' AND '20210125'
    AND user_key NOT IN (SELECT user_key FROM ga4_growth.scripted_users)
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8
ORDER BY sessions DESC, 1, 2, 3, 4, 5, 6, 7, 8;
