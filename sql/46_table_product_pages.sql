-- One row per session and product page address: was the page opened, and was a view_item event recorded for it?
-- A product address is a path that has view_item events without items and none with items, as in sql/41.
-- landing: the first page view of the session was this address. only_address: the session opened no other address.
CREATE OR REPLACE TABLE ga4_growth.product_pages AS
WITH event_rows AS (
    SELECT
        FARM_FINGERPRINT(user_pseudo_id) AS user_key,
        event_timestamp AS ts,
        event_date,
        event_name,
        ARRAY_LENGTH(items) = 0 AS no_items,
        (
            SELECT AS STRUCT
                MAX(IF(key = 'ga_session_id', value.int_value, NULL)) AS session_id,
                REGEXP_REPLACE(
                    REGEXP_EXTRACT(
                        MAX(IF(key = 'page_location', value.string_value, NULL)), r'^https?://[^/]+/([^?#]*)'
                    ),
                    r'/$',
                    ''
                ) AS path
            FROM UNNEST(event_params)
        ).*
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
        AND event_name IN ('page_view', 'view_item', 'user_engagement', 'scroll')
),

with_page_kind AS (
    SELECT
        *,
        COUNTIF(event_name = 'view_item' AND no_items) OVER (PARTITION BY path) > 0
        AND COUNTIF(event_name = 'view_item' AND NOT no_items) OVER (PARTITION BY path) = 0 AS product_address,
        FIRST_VALUE(IF(event_name = 'page_view', path, NULL) IGNORE NULLS) OVER (
            PARTITION BY user_key, session_id
            ORDER BY ts, path
            ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
        ) AS first_path,
        COUNT(DISTINCT IF(event_name = 'page_view', path, NULL)) OVER (PARTITION BY user_key, session_id) AS addresses,
        COUNTIF(event_name IN ('user_engagement', 'scroll'))
            OVER (PARTITION BY user_key, session_id)
            AS engagement_events
    FROM event_rows
)

SELECT
    user_key,
    session_id,
    path,
    MIN(event_date) AS day,
    COUNTIF(event_name = 'page_view') AS page_views,
    COUNTIF(event_name = 'view_item') AS recorded_views,
    ANY_VALUE(first_path) = path AS landing,
    ANY_VALUE(addresses) = 1 AS only_address,
    ANY_VALUE(engagement_events) AS engagement_events
FROM with_page_kind
WHERE product_address AND event_name IN ('page_view', 'view_item')
GROUP BY user_key, session_id, path;
