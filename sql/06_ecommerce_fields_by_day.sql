-- Per day and ecommerce event: how often item, price, order ID and revenue fields are missing.
SELECT
    event_date,
    event_name,
    COUNT(*) AS events,
    COUNTIF(ARRAY_LENGTH(items) = 0) AS no_items,
    COUNTIF(ARRAY_LENGTH(items) > 0 AND NOT EXISTS (
        SELECT 1 FROM UNNEST(items)
        WHERE item_name NOT IN ('', '(not set)')
    )) AS items_without_name,
    COUNTIF(ARRAY_LENGTH(
        items) > 0 AND NOT EXISTS (
        SELECT 1 FROM UNNEST(items)
        WHERE price > 0
    ))
        AS items_without_price,
    COUNTIF(event_name = 'purchase' AND IFNULL(ecommerce.transaction_id, '') IN ('', '(not set)')) AS purchase_no_id,
    COUNTIF(event_name = 'purchase' AND IFNULL(ecommerce.purchase_revenue_in_usd, 0) = 0) AS purchase_no_revenue,
    ROUND(SUM(IF(event_name = 'purchase', ecommerce.purchase_revenue_in_usd, 0)), 2) AS revenue_usd
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
    AND event_name IN (
        'view_item', 'select_item', 'add_to_cart', 'begin_checkout', 'add_shipping_info', 'add_payment_info',
        'purchase'
    )
GROUP BY event_date, event_name
ORDER BY event_date, event_name;
