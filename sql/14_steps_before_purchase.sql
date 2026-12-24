-- For each purchase event: did the same session have each earlier step, and are the timestamps in order?
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_name,
        event_timestamp AS ts,
        ecommerce.purchase_revenue_in_usd AS rev,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
        AND event_name IN (
            'view_item', 'add_to_cart', 'begin_checkout', 'add_shipping_info', 'add_payment_info', 'purchase'
        )
),

with_step_times AS (
    SELECT
        *,
        MIN(IF(event_name = 'view_item', ts, NULL)) OVER s AS view_ts,
        MIN(IF(event_name = 'add_to_cart', ts, NULL)) OVER s AS cart_ts,
        MIN(IF(event_name = 'begin_checkout', ts, NULL)) OVER s AS checkout_ts,
        MIN(IF(event_name = 'add_shipping_info', ts, NULL)) OVER s AS shipping_ts,
        MIN(IF(event_name = 'add_payment_info', ts, NULL)) OVER s AS payment_ts,
        MIN(IF(event_name = 'view_item', ts, NULL)) OVER (PARTITION BY u) AS user_view_ts,
        MIN(IF(event_name = 'add_to_cart', ts, NULL)) OVER (PARTITION BY u) AS user_cart_ts
    FROM event_rows WINDOW s AS (PARTITION BY u, sid)
),

purchase_rows AS (
    SELECT * FROM with_step_times
    WHERE event_name = 'purchase'
)

SELECT
    step.name AS step_name,
    COUNT(*) AS purchases,
    COUNTIF(step.t IS NULL) AS step_never_in_session,
    COUNTIF(step.t > purchase_rows.ts) AS step_only_after_purchase,
    COUNTIF(step.t = purchase_rows.ts) AS same_timestamp,
    COUNTIF(step.t < purchase_rows.ts) AS step_before_purchase,
    ROUND(100 * COUNTIF(step.t IS NULL OR step.t >= purchase_rows.ts) / COUNT(*), 2) AS pct_without_earlier_step,
    ROUND(SUM(IF(step.t IS NULL OR step.t >= purchase_rows.ts, purchase_rows.rev, 0)), 2)
        AS revenue_without_earlier_step
FROM purchase_rows, UNNEST([
        STRUCT('1 view_item' AS name, view_ts AS t), ('2 add_to_cart', cart_ts), ('3 begin_checkout', checkout_ts),
        ('4 add_shipping_info', shipping_ts), ('5 add_payment_info', payment_ts),
        ('6 view_item, any session of the user', user_view_ts), ('7 add_to_cart, any session of the user', user_cart_ts)
    ]) AS step
GROUP BY step_name
ORDER BY step_name;
