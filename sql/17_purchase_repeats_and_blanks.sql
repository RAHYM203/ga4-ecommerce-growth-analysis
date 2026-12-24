-- Purchase events split into first record of an order, repeat of an order, and blank (no ID and no revenue).
-- For blanks: does the same session also hold a real order?
WITH purchase_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_date,
        event_timestamp AS ts,
        ecommerce.purchase_revenue_in_usd AS rev,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid,
        (
            SELECT NULLIF(NULLIF(COALESCE(value.string_value, CAST(value.int_value AS STRING)), ''), '(not set)')
            FROM UNNEST(event_params)
            WHERE key = 'transaction_id'
        ) AS full_id,
        (
            SELECT REGEXP_EXTRACT(value.string_value, r'([^/]*)$') FROM UNNEST(event_params)
            WHERE key = 'page_location')
            AS page
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name = 'purchase'
),

repeats_marked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (PARTITION BY full_id ORDER BY ts) AS n,
        ts - MIN(ts) OVER (PARTITION BY full_id) AS gap,
        COUNTIF(full_id IS NOT NULL) OVER (PARTITION BY u, sid) AS real_in_session
    FROM purchase_rows
)

SELECT
    IF(event_date <= '20210125', '1 Nov to 25 Jan', '26 to 31 Jan') AS period,
    CASE WHEN full_id IS NULL THEN 'blank' WHEN n = 1 THEN 'first record' ELSE 'repeat' END AS kind,
    COUNT(*) AS events,
    COUNT(DISTINCT CONCAT(u, '|', sid)) AS sessions,
    ROUND(SUM(rev), 2) AS revenue_usd,
    COUNTIF(full_id IS NULL AND real_in_session > 0) AS blank_with_real_order_in_session,
    COUNTIF(n > 1 AND full_id IS NOT NULL AND gap <= 60000000) AS repeat_within_1_min,
    COUNTIF(n > 1 AND full_id IS NOT NULL AND gap > 3600000000) AS repeat_after_1_hour,
    COUNTIF(page LIKE 'ordercompleted%') AS on_order_completed_page
FROM repeats_marked
GROUP BY period, kind
ORDER BY period, kind;
