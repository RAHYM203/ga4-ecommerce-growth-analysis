-- On which kind of page does each cart signal fire? A product page is an address where view_item fires
-- without items.
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_date,
        event_name,
        ARRAY_LENGTH(items) = 0 AS no_items,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'page_location'
        ) AS url
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
        AND event_name IN ('view_item', 'add_to_cart', 'select_item', 'page_view')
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
        COUNTIF(event_name = 'view_item' AND no_items) OVER (PARTITION BY path) AS product_views,
        COUNTIF(event_name = 'view_item' AND NOT no_items) OVER (PARTITION BY path) AS list_views
    FROM with_path
)

SELECT
    event_name,
    CASE
        WHEN path LIKE '%basket.html' THEN 'basket page'
        WHEN product_views > 0
            AND list_views = 0 THEN 'product page'
        WHEN product_views > 0 THEN 'both kinds seen'
        WHEN list_views > 0 THEN 'list page'
        ELSE 'other page'
    END AS page_kind,
    COUNT(*) AS events,
    COUNT(DISTINCT path) AS addresses,
    COUNT(DISTINCT u) AS users,
    COUNTIF(event_date BETWEEN '20201101' AND '20201125') AS events_1_to_25_nov,
    COUNTIF(event_date BETWEEN '20201126' AND '20210125') AS events_26_nov_to_25_jan,
    COUNTIF(event_name = 'view_item' AND no_items) AS view_item_without_items,
    APPROX_TOP_COUNT(path, 3) AS top_addresses
FROM with_page_kind
GROUP BY event_name, page_kind
ORDER BY event_name, events DESC;
