-- Is view_item a product page view? Item rows per event, and whether the page title is a category or list page.
-- Category pages have titles such as "Apparel | Google Merchandise Store"; product pages carry only the
-- product name.
WITH view_events AS (
    SELECT
        user_pseudo_id AS u,
        ARRAY_LENGTH(items) AS n,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'page_title'
        ) AS title
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name = 'view_item'
)

SELECT
    CASE
        WHEN n = 0 THEN '0 items'
        WHEN n = 1 THEN '1 item'
        WHEN n < 12 THEN '2 to 11 items'
        ELSE '12 or more items'
    END AS items_in_event,
    COUNT(*) AS events,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_events,
    COUNT(DISTINCT u) AS users,
    COUNTIF(title LIKE '%| Google Merchandise Store%') AS on_category_page,
    COUNTIF(title IS NULL) AS title_missing,
    APPROX_TOP_COUNT(title, 3) AS top_titles
FROM view_events
GROUP BY items_in_event
ORDER BY events DESC;
