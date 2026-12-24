-- Sessions that reach each shopping step, per day of the session's first event, and
-- purchase sessions that never recorded an add_to_cart or view_item.
WITH session_steps AS (
    SELECT
        user_pseudo_id
            AS u,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid,
        MIN(event_date) AS day,
        LOGICAL_OR(event_name = 'view_item') AS viewed,
        LOGICAL_OR(event_name = 'add_to_cart') AS carted,
        LOGICAL_OR(event_name = 'begin_checkout') AS checkout,
        LOGICAL_OR(event_name = 'add_shipping_info') AS shipping,
        LOGICAL_OR(event_name = 'add_payment_info') AS payment,
        LOGICAL_OR(event_name = 'purchase') AS bought
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
    GROUP BY u, sid
)

SELECT
    day,
    COUNT(*) AS sessions,
    COUNTIF(viewed) AS view_item,
    COUNTIF(carted) AS add_to_cart,
    COUNTIF(checkout) AS begin_checkout,
    COUNTIF(shipping) AS add_shipping_info,
    COUNTIF(payment) AS add_payment_info,
    COUNTIF(bought) AS purchase,
    COUNTIF(bought AND NOT carted) AS purchase_without_cart,
    COUNTIF(bought AND NOT viewed) AS purchase_without_view
FROM session_steps
GROUP BY day
ORDER BY day;
