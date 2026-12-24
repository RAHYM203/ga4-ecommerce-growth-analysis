-- Ties and order of steps inside sessions with a purchase. Each step uses its first event in the session.
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_name,
        event_timestamp AS ts,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),

tied_groups AS (
    SELECT
        *,
        COUNT(*) OVER (PARTITION BY u, ts) AS same_ts,
        COUNT(*) OVER (PARTITION BY u, ts, event_name) AS same_event
    FROM event_rows
),

session_times AS (
    SELECT
        u,
        sid,
        COUNT(*) AS events,
        COUNTIF(same_ts > 1) AS tied,
        COUNTIF(same_event > 1) AS repeated,
        MIN(IF(event_name = 'view_item', ts, NULL)) AS v,
        MIN(IF(event_name = 'add_to_cart', ts, NULL)) AS c,
        MIN(IF(event_name = 'begin_checkout', ts, NULL)) AS b,
        MIN(IF(event_name = 'add_shipping_info', ts, NULL)) AS h,
        MIN(IF(event_name = 'add_payment_info', ts, NULL)) AS a,
        MIN(IF(event_name = 'purchase', ts, NULL)) AS p
    FROM tied_groups
    GROUP BY u, sid
)

SELECT
    SUM(events) AS events,
    SUM(tied) AS events_tied_with_another,
    SUM(repeated) AS events_with_same_name_and_time,
    COUNTIF(p IS NOT NULL) AS purchase_sessions,
    COUNTIF(p IS NOT NULL AND c < v) AS cart_before_view,
    COUNTIF(p IS NOT NULL AND b < c) AS checkout_before_cart,
    COUNTIF(p IS NOT NULL AND h < b) AS shipping_before_checkout,
    COUNTIF(p IS NOT NULL AND h = b) AS shipping_tied_with_checkout,
    COUNTIF(p IS NOT NULL AND a < h) AS payment_before_shipping,
    COUNTIF(p IS NOT NULL AND a = h) AS payment_tied_with_shipping,
    COUNTIF(p < a) AS purchase_before_payment,
    COUNTIF(p = a) AS purchase_tied_with_payment,
    COUNTIF(b IS NOT NULL) AS checkout_sessions,
    COUNTIF(h IS NOT NULL) AS shipping_sessions,
    COUNTIF(b IS NOT NULL AND h IS NULL) AS checkout_without_shipping,
    COUNTIF(h IS NOT NULL AND b IS NULL) AS shipping_without_checkout
FROM session_times;
