-- One row per order: the first purchase event of each full transaction_id.
CREATE OR REPLACE TABLE ga4_growth.orders AS
WITH purchase_rows AS (
    SELECT
        FARM_FINGERPRINT(user_pseudo_id) AS user_key,
        event_date AS day,
        event_timestamp AS ts,
        ecommerce.purchase_revenue_in_usd AS revenue,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS session_id,
        (
            SELECT NULLIF(NULLIF(COALESCE(value.string_value, CAST(value.int_value AS STRING)), ''), '(not set)')
            FROM UNNEST(event_params)
            WHERE key = 'transaction_id'
        ) AS order_id
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name = 'purchase'
)

SELECT * FROM purchase_rows
WHERE order_id IS NOT NULL
QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY ts) = 1;
