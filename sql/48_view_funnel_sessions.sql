-- One row per session with the funnel rules, so that every analysis query uses the same ones.
-- Letters in steps (sql/41_table_sessions.sql): V product page view, A add_to_cart, B basket page view,
--   K begin_checkout, P add_payment_info, O purchase. 'V.*[AB].*K' means: a product view, later a cart signal,
--   later a checkout.
-- reached_*: the step and every step before it happened, in time order. has_*: the step happened at any point.
CREATE OR REPLACE VIEW ga4_growth.funnel_sessions AS
WITH session_steps AS (
    SELECT
        user_key,
        session_id,
        session_number,
        day,
        events,
        has_gclid,
        IFNULL(steps, '') AS steps
    FROM ga4_growth.sessions
)

SELECT
    s.*,
    IF(s.session_number = 1, 'new', 'returning') AS visitor,
    a.user_key IS NOT NULL AS looks_automated,
    -- Cart steps are recorded from 26 November; purchases lose their revenue from 26 January.
    s.day BETWEEN '20201126' AND '20210125' AS in_funnel_period,
    REGEXP_CONTAINS(s.steps, 'V') AS reached_product,
    REGEXP_CONTAINS(s.steps, 'V.*[AB]') AS reached_cart,
    REGEXP_CONTAINS(s.steps, 'V.*[AB].*K') AS reached_checkout,
    REGEXP_CONTAINS(s.steps, 'V.*[AB].*K.*P') AS reached_payment,
    REGEXP_CONTAINS(s.steps, 'V.*[AB].*K.*P.*O') AS reached_purchase,
    REGEXP_CONTAINS(s.steps, 'A') AS has_add_to_cart,
    REGEXP_CONTAINS(s.steps, 'B') AS has_basket_page,
    REGEXP_CONTAINS(s.steps, 'K') AS has_checkout,
    REGEXP_CONTAINS(s.steps, 'P') AS has_payment,
    REGEXP_CONTAINS(s.steps, 'O') AS has_purchase
FROM session_steps AS s
LEFT JOIN ga4_growth.scripted_users AS a ON s.user_key = a.user_key;
