-- How many orders, and how much revenue, each order definition gives.
-- Each order counts once with its highest revenue. Period B leaves out 26-31 January, when revenue is mostly
-- missing.
WITH purchase_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_date,
        event_timestamp AS ts,
        ecommerce.purchase_revenue_in_usd AS rev,
        (SELECT SUM(item_revenue_in_usd) FROM UNNEST(items)) AS item_rev,
        NULLIF(NULLIF(ecommerce.transaction_id, ''), '(not set)') AS short_id,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid,
        (
            SELECT NULLIF(NULLIF(COALESCE(value.string_value, CAST(value.int_value AS STRING)), ''), '(not set)')
            FROM UNNEST(event_params)
            WHERE key = 'transaction_id'
        ) AS full_id
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name = 'purchase'
),

keyed AS (
    SELECT
        d.name,
        d.k,
        purchase_rows.u,
        purchase_rows.event_date,
        purchase_rows.rev,
        purchase_rows.item_rev
    FROM purchase_rows, UNNEST([
            STRUCT('1 every purchase event' AS name, CONCAT(u, '|', ts) AS k),
            ('2 distinct ecommerce.transaction_id, missing IDs dropped', short_id),
            ('3 distinct full transaction_id parameter', full_id),
            ('4 full ID, or user and session when it is missing', COALESCE(full_id, CONCAT(u, '|', sid))),
            ('5 one order per user and session', CONCAT(u, '|', sid))
        ]) AS d
    WHERE d.k IS NOT NULL
),

orders AS (
    SELECT
        period,
        name,
        k,
        MIN(u) AS u,
        MAX(rev) AS rev,
        MAX(item_rev) AS item_rev,
        COUNT(*) AS events
    FROM keyed,
        UNNEST(IF(event_date <= '20210125', ['A all 92 days', 'B 1 Nov to 25 Jan'], ['A all 92 days'])) AS period
    GROUP BY period, name, k
)

SELECT
    period,
    name AS definition,
    COUNT(*) AS orders,
    COUNT(DISTINCT u) AS purchasers,
    SUM(events) AS events_covered,
    ROUND(SUM(rev), 2) AS revenue_usd,
    ROUND(SUM(item_rev), 2) AS item_revenue_usd,
    COUNTIF(rev = 0) AS orders_without_revenue,
    ROUND(SUM(rev) / COUNTIF(rev > 0), 2) AS average_order_usd
FROM orders
GROUP BY period, definition
ORDER BY period, definition;
