-- One row per item name: its most common category and price, and how often it is listed, checked out and bought.
SELECT
    i.item_name,
    APPROX_TOP_COUNT(NULLIF(NULLIF(i.item_category, ''), '(not set)'), 1)[SAFE_OFFSET(0)].value AS category,
    COUNT(DISTINCT i.item_category) AS categories,
    COUNT(DISTINCT i.item_id) AS item_ids,
    APPROX_QUANTILES(i.price, 2)[OFFSET(1)] AS median_price,
    COUNTIF(event_name = 'view_item') AS list_rows,
    COUNTIF(event_name = 'add_to_cart' AND i.quantity > 0) AS cart_rows,
    COUNTIF(event_name = 'begin_checkout') AS checkout_rows,
    COUNTIF(event_name = 'purchase') AS purchase_rows
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`, UNNEST(items) AS i
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND i.item_name NOT IN ('', '(not set)')
GROUP BY i.item_name
ORDER BY list_rows DESC;
