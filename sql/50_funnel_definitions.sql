-- Session funnel, 26 Nov 2020 to 25 Jan 2021, under five first-step and cart definitions. Steps must happen
-- in time order.
-- Letters in steps: see sql/41_table_sessions.sql.
WITH session_steps AS (
    SELECT IFNULL(steps, '') AS steps FROM ga4_growth.sessions
    WHERE day BETWEEN '20201126' AND '20210125'
)

SELECT
    d.name AS definition,
    COUNT(*) AS sessions,
    COUNTIF(REGEXP_CONTAINS(steps, 'O')) AS all_purchase_sessions,
    COUNTIF(REGEXP_CONTAINS(steps, d.v)) AS product_view,
    COUNTIF(REGEXP_CONTAINS(steps, CONCAT(d.v, '.*', d.c))) AS cart,
    COUNTIF(REGEXP_CONTAINS(steps, CONCAT(d.v, '.*', d.c, '.*K'))) AS checkout,
    COUNTIF(REGEXP_CONTAINS(steps, CONCAT(d.v, '.*', d.c, '.*K.*P'))) AS payment,
    COUNTIF(REGEXP_CONTAINS(steps, CONCAT(d.v, '.*', d.c, '.*K.*P.*O'))) AS purchase
FROM session_steps, UNNEST([
        STRUCT('1 main: product page event, then add_to_cart or basket page' AS name, 'V' AS v, '[AB]' AS c),
        ('2 literal: product page event, then add_to_cart only', 'V', 'A'),
        ('3 any view_item, then add_to_cart only', '[VL]', 'A'),
        ('4 product page address opened, then add_to_cart or basket page', '[VW]', '[AB]'),
        ('5 any product or list view, then add_to_cart or basket page', '[VLW]', '[AB]')
    ]) AS d
GROUP BY definition
ORDER BY definition;
