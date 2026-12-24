-- Order IDs. short_id = ecommerce.transaction_id; full_id = the transaction_id event parameter.
WITH purchase_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_date,
        event_timestamp AS ts,
        items,
        ecommerce AS o,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid,
        (
            SELECT COALESCE(value.string_value, CAST(value.int_value AS STRING)) FROM UNNEST(event_params)
            WHERE key = 'transaction_id'
        ) AS full_id,
        (
            SELECT COALESCE(value.double_value, value.float_value, value.int_value) FROM UNNEST(event_params)
            WHERE key = 'value'
        ) AS value,
        (
            SELECT COALESCE(value.double_value, value.float_value, value.int_value) FROM UNNEST(event_params)
            WHERE key = 'tax'
        ) AS tax,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'currency'
        ) AS currency
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name = 'purchase'
),

keyed AS (
    SELECT
        *,
        NULLIF(NULLIF(o.transaction_id, ''), '(not set)') AS short_id,
        NULLIF(NULLIF(full_id, ''), '(not set)') AS long_id,
        TO_JSON_STRING(STRUCT(u, sid, o, items, full_id, value)) AS content
    FROM purchase_rows
),

id_checks AS (
    SELECT
        *,
        COUNT(*) OVER (PARTITION BY short_id) AS short_events,
        COUNT(DISTINCT u) OVER (PARTITION BY short_id) AS short_users,
        COUNT(DISTINCT event_date) OVER (PARTITION BY short_id) AS short_days,
        COUNT(DISTINCT long_id) OVER (PARTITION BY short_id) AS short_longs,
        COUNT(*) OVER (PARTITION BY long_id) AS long_events,
        COUNT(DISTINCT u) OVER (PARTITION BY long_id) AS long_users,
        COUNT(DISTINCT event_date) OVER (PARTITION BY long_id) AS long_days,
        COUNT(DISTINCT o.purchase_revenue_in_usd) OVER (PARTITION BY long_id) AS long_revenues,
        ROW_NUMBER() OVER (PARTITION BY content ORDER BY ts) AS copy_no,
        ROW_NUMBER() OVER (PARTITION BY content, ts ORDER BY ts) AS exact_copy_no
    FROM keyed
)

SELECT
    COUNT(*) AS purchase_events,
    COUNT(DISTINCT u) AS purchasers,
    ROUND(SUM(o.purchase_revenue_in_usd), 2) AS revenue_usd,
    COUNTIF(o.transaction_id IS NULL) AS short_null,
    COUNTIF(o.transaction_id = '') AS short_empty,
    COUNTIF(o.transaction_id = '(not set)') AS short_not_set,
    ROUND(SUM(IF(short_id IS NULL, o.purchase_revenue_in_usd, 0)), 2) AS revenue_without_short_id,
    COUNT(DISTINCT o.transaction_id) AS distinct_short_raw,
    COUNT(DISTINCT short_id) AS distinct_short,
    COUNTIF(full_id IS NULL) AS full_missing,
    COUNTIF(full_id = '') AS full_empty,
    COUNT(DISTINCT long_id) AS distinct_full,
    COUNTIF(short_id IS NOT NULL AND long_id IS NOT NULL) AS both_ids,
    COUNTIF(ENDS_WITH(long_id, LPAD(short_id, 6, '0'))) AS short_is_last_6_digits_of_full,
    COUNT(DISTINCT IF(short_events > 1, short_id, NULL)) AS short_with_several_events,
    COUNT(DISTINCT IF(short_users > 1, short_id, NULL)) AS short_with_several_users,
    COUNT(DISTINCT IF(short_days > 1, short_id, NULL)) AS short_with_several_days,
    COUNT(DISTINCT IF(short_longs > 1, short_id, NULL)) AS short_with_several_full_ids,
    COUNT(DISTINCT IF(long_events > 1, long_id, NULL)) AS full_with_several_events,
    COUNT(DISTINCT IF(long_users > 1, long_id, NULL)) AS full_with_several_users,
    COUNT(DISTINCT IF(long_days > 1, long_id, NULL)) AS full_with_several_days,
    COUNT(DISTINCT IF(long_revenues > 1, long_id, NULL)) AS full_with_several_revenues,
    COUNTIF(exact_copy_no > 1) AS exact_duplicates,
    COUNTIF(copy_no > 1) AS same_content_other_time,
    ROUND(SUM(IF(copy_no > 1, o.purchase_revenue_in_usd, 0)), 2) AS revenue_same_content_other_time,
    COUNTIF(copy_no > 1 AND long_id IS NULL AND IFNULL(o.purchase_revenue_in_usd, 0) > 0)
        AS repeats_without_id_with_revenue
FROM id_checks;
