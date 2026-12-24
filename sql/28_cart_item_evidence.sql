-- Which item in an add_to_cart event was added? Events often hold a whole product list.
WITH cart_events AS (
    SELECT
        ARRAY_LENGTH(items) AS n,
        (SELECT COUNTIF(quantity > 0) FROM UNNEST(items)) AS with_quantity,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'page_title'
        ) AS title,
        (SELECT STRING_AGG(item_name, ' ; ' LIMIT 3) FROM UNNEST(items)) AS names,
        event_date
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name IN ('add_to_cart')
)

SELECT
    IF(n = 1, '1 item', IF(n < 12, '2 to 11 items', '12 or more items')) AS items_in_event,
    LEAST(with_quantity, 2) AS items_with_quantity,
    title LIKE '%| Google Merchandise Store%' AS category_title,
    COUNT(*) AS events,
    MIN(event_date) AS first_day,
    APPROX_TOP_COUNT(title, 3) AS top_titles,
    APPROX_TOP_COUNT(names, 3) AS top_items
FROM cart_events
GROUP BY 1, 2, 3
ORDER BY events DESC;
