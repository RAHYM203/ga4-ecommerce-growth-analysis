-- NULLs and placeholders in item fields, per item row, for the main ecommerce events.
SELECT
    event_name,
    f.field,
    CASE
        WHEN f.value IS NULL THEN 'NULL'
        WHEN f.value = '' THEN 'empty'
        WHEN f.value IN ('<Other>', '(not set)', '(data deleted)') THEN f.value
        ELSE 'real value'
    END AS kind,
    COUNT(*) AS item_rows,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY event_name, f.field), 2) AS pct_item_rows,
    ROUND(SUM(i.item_revenue_in_usd), 2) AS item_revenue_usd
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`, UNNEST(items) AS i, UNNEST([
        STRUCT('item_id' AS field, i.item_id AS value), ('item_name', i.item_name), ('item_brand', i.item_brand),
        ('item_variant', i.item_variant), ('item_category', i.item_category), ('item_list_name', i.item_list_name),
        ('coupon', i.coupon), ('price', CAST(i.price AS STRING)), ('quantity', CAST(i.quantity AS STRING)),
        ('item_revenue_in_usd', CAST(i.item_revenue_in_usd AS STRING))
    ]) AS f
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
    AND event_name IN ('view_item', 'add_to_cart', 'begin_checkout', 'purchase')
GROUP BY event_name, f.field, kind
ORDER BY event_name, f.field, item_rows DESC;
