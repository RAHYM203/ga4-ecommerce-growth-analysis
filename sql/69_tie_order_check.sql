-- Does the order of events with the same timestamp change the step from product page to cart?
-- sql/41 puts tied events in funnel order. The strict version counts a cart signal only when it is later than the
-- first product view, so a tie does not count. 26 Nov 2020 to 25 Jan 2021, without the traffic that looks automated.
WITH session_times AS (
    SELECT
        user_key,
        session_id,
        MIN(IF(step = 'product', ts, NULL)) AS first_view_ts,
        MAX(IF(step IN ('add', 'basket'), ts, NULL)) AS last_cart_ts
    FROM ga4_growth.shop_events
    GROUP BY user_key, session_id
)

SELECT
    visitor,
    COUNTIF(reached_product) AS product_view,
    COUNTIF(reached_cart) AS cart,
    COUNTIF(last_cart_ts >= first_view_ts) AS cart_ties_in_funnel_order,
    COUNTIF(last_cart_ts > first_view_ts) AS cart_strictly_later
FROM ga4_growth.funnel_sessions
JOIN session_times USING (user_key, session_id)
WHERE in_funnel_period AND NOT looks_automated
GROUP BY visitor
ORDER BY visitor;
