-- One row per page view, product view, cart or purchase event, with its time: for measures per user over
-- several sessions (test plan).
-- step: product (product page view), add (add_to_cart), purchase, or the page: basket, signin, yourinfo,
-- payment, registersuccess, home, other.
-- page_before: the page viewed just before in the same session (page views only).
CREATE OR REPLACE TABLE ga4_growth.shop_events AS
WITH event_rows AS (
    SELECT
        FARM_FINGERPRINT(user_pseudo_id) AS user_key,
        event_timestamp AS ts,
        event_name,
        ARRAY_LENGTH(items) = 0 AS no_items,
        (
            SELECT AS STRUCT
                MAX(IF(key = 'ga_session_id', value.int_value, NULL)) AS session_id,
                MAX(
                    IF(
                        key = 'page_location',
                        REGEXP_REPLACE(REGEXP_EXTRACT(value.string_value, r'^https?://[^/]+/?([^?#]*)'), r'/$', ''),
                        NULL
                    )
                ) AS path
            FROM UNNEST(event_params)
        ).*
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
        AND event_name IN ('view_item', 'add_to_cart', 'purchase', 'page_view')
),

shop_steps AS (
    SELECT DISTINCT
        user_key,
        session_id,
        ts,
        CASE
            WHEN event_name = 'view_item' THEN 'product'
            WHEN event_name = 'add_to_cart' THEN 'add'
            WHEN event_name = 'purchase' THEN 'purchase'
            WHEN path IN ('basket.html', 'signin.html', 'yourinfo.html', 'payment.html', 'registersuccess.html')
                THEN REPLACE(path, '.html', '')
            WHEN path IN ('', 'store.html') THEN 'home'
            ELSE 'other'
        END AS step,
        event_name = 'page_view' AS is_page
    FROM event_rows
    WHERE event_name != 'view_item' OR no_items
)

SELECT
    user_key,
    session_id,
    ts,
    step,
    IF(is_page, LAG(step) OVER (PARTITION BY user_key, session_id, is_page ORDER BY ts, step), NULL) AS page_before
FROM shop_steps;
