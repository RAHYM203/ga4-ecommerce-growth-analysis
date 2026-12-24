-- A look at real purchase rows: order fields next to the item totals.
SELECT
    event_date,
    event_timestamp,
    user_pseudo_id,
    ecommerce.*,
    ARRAY_LENGTH(items) AS item_rows,
    (SELECT SUM(item_revenue) FROM UNNEST(items)) AS item_revenue,
    (SELECT SUM(price * quantity) FROM UNNEST(items)) AS price_x_quantity,
    (
        SELECT value.string_value FROM UNNEST(event_params)
        WHERE key = 'currency'
    ) AS currency,
    (
        SELECT COALESCE(value.double_value, value.float_value, value.int_value) FROM UNNEST(event_params)
        WHERE key = 'value'
    ) AS value_param,
    (
        SELECT COALESCE(value.double_value, value.float_value, value.int_value) FROM UNNEST(event_params)
        WHERE key = 'tax'
    ) AS tax_param,
    (
        SELECT value.string_value FROM UNNEST(event_params)
        WHERE key = 'transaction_id'
    ) AS transaction_id_param
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name = 'purchase'
ORDER BY FARM_FINGERPRINT(CONCAT(user_pseudo_id, CAST(event_timestamp AS STRING)))
LIMIT 25;
