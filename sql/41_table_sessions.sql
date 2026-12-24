-- One row per session (user and ga_session_id). All event_params are read with subqueries, so no event is
-- multiplied.
-- steps holds the shopping steps in time order, one letter each:
--   L list view (view_item with items), V product page view (view_item without items), W page_view on a
--   product page address,
--   A add_to_cart, B basket page view, K begin_checkout, P add_payment_info, O purchase.
-- Ties: events with the same timestamp are put in funnel order, so a tie never breaks the order.
CREATE OR REPLACE TABLE ga4_growth.sessions AS
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_timestamp AS ts,
        event_date,
        event_name,
        device.category AS device,
        geo.country AS country,
        ARRAY_LENGTH(items) = 0 AS no_items,
        (
            SELECT AS STRUCT
                MAX(IF(key = 'ga_session_id', value.int_value, NULL)) AS sid,
                MAX(IF(key = 'ga_session_number', value.int_value, NULL)) AS snum,
                MAX(IF(key = 'page_location', value.string_value, NULL)) AS url,
                MAX(IF(key = 'source', value.string_value, NULL)) AS source,
                MAX(IF(key = 'medium', value.string_value, NULL)) AS medium,
                COUNTIF(key = 'gclid') > 0 AS gclid
            FROM UNNEST(event_params)
        ).*
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),

with_path AS (
    SELECT
        *,
        REGEXP_REPLACE(REGEXP_EXTRACT(url, r'^https?://[^/]+/([^?#]*)'), r'/$', '') AS path
    FROM event_rows
),

with_page_kind AS (
    SELECT
        *,
        COUNTIF(event_name = 'view_item' AND no_items) OVER (PARTITION BY path) > 0
        AND COUNTIF(event_name = 'view_item' AND NOT no_items) OVER (PARTITION BY path) = 0 AS product_address
    FROM with_path
),

with_step AS (
    SELECT
        *,
        CASE
            WHEN event_name = 'view_item' THEN IF(no_items, 'V', 'L')
            WHEN event_name = 'add_to_cart' THEN 'A'
            WHEN event_name = 'begin_checkout' THEN 'K'
            WHEN event_name = 'add_payment_info' THEN 'P'
            WHEN event_name = 'purchase' THEN 'O'
            WHEN event_name = 'page_view' AND path LIKE '%basket.html' THEN 'B'
            WHEN event_name = 'page_view' AND product_address THEN 'W'
        END AS step
    FROM with_page_kind
)

SELECT
    FARM_FINGERPRINT(u) AS user_key,
    sid AS session_id,
    MAX(snum) AS session_number,
    MIN(event_date) AS day,
    MIN(ts) AS start_ts,
    ARRAY_AGG(device ORDER BY ts, device LIMIT 1)[OFFSET(0)] AS device,
    ARRAY_AGG(country ORDER BY ts, country LIMIT 1)[OFFSET(0)] AS country,
    STRING_AGG(step, '' ORDER BY ts, STRPOS('LVWABKPO', step)) AS steps,
    COUNT(*) AS events,
    COUNTIF(event_name = 'page_view') AS page_views,
    LOGICAL_OR(gclid) AS has_gclid,
    ARRAY_AGG(
        IF(source IS NULL, NULL, CONCAT(source, ' / ', IFNULL(medium, ''))) IGNORE NULLS
        ORDER BY CONTAINS_SUBSTR(source, 'googlemerchandisestore'), ts, source, medium LIMIT 1
    )[SAFE_OFFSET(0)] AS session_source
FROM with_step
GROUP BY u, sid;
