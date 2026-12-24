-- Users by the traffic_source on their first event in the period. Orders use the recommended definition
-- (first record of each full transaction_id), so revenue here is without repeats.
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_timestamp AS ts,
        event_name,
        traffic_source.source AS source,
        traffic_source.medium AS medium,
        ecommerce.purchase_revenue_in_usd AS rev,
        IF(
            event_name = 'purchase',
            (
                SELECT NULLIF(NULLIF(COALESCE(value.string_value, CAST(value.int_value AS STRING)), ''), '(not set)')
                FROM UNNEST(event_params)
                WHERE key = 'transaction_id'
            ),
            NULL
        ) AS full_id
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),

first_values AS (
    SELECT
        *,
        full_id IS NOT NULL AND ROW_NUMBER() OVER (PARTITION BY full_id ORDER BY ts) = 1 AS is_order
    FROM event_rows
),

users AS (
    SELECT
        u,
        ARRAY_AGG(STRUCT(source, medium) ORDER BY ts, event_name LIMIT 1)[OFFSET(0)].*,
        LOGICAL_OR(event_name = 'first_visit') AS new_user,
        COUNTIF(is_order) AS orders,
        SUM(IF(is_order, rev, 0)) AS revenue
    FROM first_values
    GROUP BY u
)

SELECT
    CASE
        WHEN source LIKE '%googlemerchandisestore%' THEN '3 own site'
        WHEN medium IN ('<Other>', '(data deleted)') THEN '4 medium hidden'
        WHEN source IN ('<Other>', '(data deleted)') THEN '2 only medium known'
        ELSE '1 source and medium known'
    END AS class,
    COUNT(*) AS users,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_users,
    COUNTIF(new_user) AS new_users,
    SUM(orders) AS orders,
    ROUND(SUM(revenue), 2) AS revenue_usd,
    ROUND(100 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS pct_revenue
FROM users
GROUP BY class
ORDER BY class;
