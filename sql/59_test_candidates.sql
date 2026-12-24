-- Inputs for the test plan, per user (browser), without the traffic that looks automated.
-- A user becomes eligible at the first exposure inside the period. Results count for 7 days (168 hours) after it.
--   sign-in page:     opens the sign-in page straight from the basket; success = opens the information form
--   information form: opens the information form; success = opens the payment page
--   product page:     opens a product page; success = adds to cart or opens the basket
-- Exposures end on 18 January, so that all 7 days fall before purchases lose their revenue (26 January).
-- full: 26 Nov to 18 Jan (54 days). late: 25 Dec to 18 Jan (25 days); a user seen earlier can enter again,
-- as in a new test.
WITH shop_rows AS (
    SELECT * FROM ga4_growth.shop_events
    WHERE user_key NOT IN (SELECT user_key FROM ga4_growth.scripted_users)
),

periods AS (
    SELECT * FROM UNNEST([
            STRUCT('full' AS period, TIMESTAMP '2020-11-26' AS starts, TIMESTAMP '2021-01-19' AS ends, 54 AS days),
            ('late', TIMESTAMP '2020-12-25', TIMESTAMP '2021-01-19', 25)
        ])
),

-- One row per candidate, period and user: t0 is the first exposure.
exposed AS (
    SELECT
        c.candidate,
        p.period,
        p.days,
        shop_rows.user_key,
        MIN(ts) AS t0,
        ARRAY_AGG(session_id ORDER BY ts LIMIT 1)[OFFSET(0)] AS session_id
    FROM shop_rows
    JOIN
        UNNEST([
            STRUCT('sign-in page' AS candidate, 'signin' AS step),
            ('information form', 'yourinfo'),
            ('product page', 'product')
        ]) AS c
        ON shop_rows.step = c.step AND (c.step != 'signin' OR shop_rows.page_before = 'basket')
    JOIN periods AS p
        ON TIMESTAMP_MICROS(ts) >= p.starts AND TIMESTAMP_MICROS(ts) < p.ends
    GROUP BY 1, 2, 3, 4
),

-- What the same user did in the 7 days after t0.
result AS (
    SELECT
        x.candidate,
        x.period,
        x.days,
        x.user_key,
        x.session_id,
        LOGICAL_OR(good) AS success,
        LOGICAL_OR(good AND later.ts <= t0 + 86400000000) AS success_1_day,
        LOGICAL_OR(later.step = 'purchase') AS bought,
        LOGICAL_OR(is_payment) AS reached_payment
    FROM exposed AS x
    LEFT JOIN (
        SELECT
            *,
            step = 'yourinfo' AS is_info,
            step = 'payment' AS is_payment,
            step IN ('add', 'basket') AS is_cart
        FROM shop_rows
        WHERE step IN ('yourinfo', 'payment', 'add', 'basket', 'purchase')
    ) AS later
        ON later.user_key = x.user_key AND later.ts > x.t0 AND later.ts <= x.t0 + 7 * 86400000000,
        UNNEST([IFNULL(
            CASE x.candidate WHEN 'sign-in page' THEN is_info WHEN 'information form' THEN is_payment ELSE is_cart END,
            FALSE
        )]) AS good
    GROUP BY 1, 2, 3, 4, 5
),

-- Revenue is summed apart from the events, so that no order is counted twice.
money AS (
    SELECT
        x.candidate,
        x.period,
        x.user_key,
        SUM(o.revenue) AS revenue
    FROM exposed AS x
    JOIN ga4_growth.orders AS o
        ON o.user_key = x.user_key AND o.ts > x.t0 AND o.ts <= x.t0 + 7 * 86400000000
    GROUP BY 1, 2, 3
)

SELECT
    candidate,
    period,
    ANY_VALUE(days) AS days,
    visitor,
    COUNT(*) AS users,
    COUNTIF(success) AS successes,
    COUNTIF(success_1_day) AS successes_1_day,
    COUNTIF(reached_payment) AS reached_payment,
    COUNTIF(bought) AS buyers,
    COUNTIF(bought AND success) AS buyers_with_success,
    SUM(IFNULL(revenue, 0)) AS revenue,
    SUM(POW(IFNULL(revenue, 0), 2)) AS revenue_squares
FROM result
LEFT JOIN money USING (candidate, period, user_key)
JOIN (
    SELECT
        user_key,
        session_id,
        IF(session_number = 1, 'new', 'returning') AS visitor
    FROM ga4_growth.sessions
) USING (user_key, session_id)
GROUP BY candidate, period, visitor
ORDER BY candidate, period, visitor;
