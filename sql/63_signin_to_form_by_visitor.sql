-- Sessions that opened the sign-in page straight from the basket: how many go directly to the information
-- form, and is there any sign of a new account?
-- A first-ever session cannot have signed in before in this browser.
-- 26 Nov 2020 to 25 Jan 2021, without the traffic that looks automated.
WITH session_pages AS (
    SELECT
        user_key,
        session_id,
        ARRAY_AGG(step ORDER BY ts, step) AS pages
    FROM ga4_growth.shop_events
    WHERE step NOT IN ('product', 'add')
    GROUP BY 1, 2
),

with_signin_position AS (
    SELECT
        *,
        (
            SELECT MIN(i) FROM UNNEST(pages) AS q WITH OFFSET i
            WHERE q = 'signin'
        ) AS pos
    FROM session_pages
),

signin_visits AS (
    SELECT
        user_key,
        session_id,
        (
            SELECT q FROM UNNEST(pages) AS q WITH OFFSET i
            WHERE i > pos AND q != 'signin'
            ORDER BY i LIMIT 1
        ) = 'yourinfo' AS straight_to_form,
        'registersuccess' IN UNNEST(pages) AS register_page,
        'purchase' IN UNNEST(pages) AS bought
    FROM with_signin_position
    WHERE pos > 0 AND pages[OFFSET(pos - 1)] = 'basket'
)

SELECT
    IF(session_number = 1, 'new', 'returning') AS visitor,
    COUNT(*) AS sessions,
    COUNTIF(straight_to_form) AS straight_to_form,
    COUNTIF(straight_to_form AND register_page) AS straight_to_form_with_register_page,
    COUNTIF(straight_to_form AND bought) AS straight_to_form_and_bought
FROM signin_visits JOIN ga4_growth.sessions USING (user_key, session_id)
WHERE day BETWEEN '20201126' AND '20210125' AND user_key NOT IN (SELECT user_key FROM ga4_growth.scripted_users)
GROUP BY visitor
ORDER BY visitor;
