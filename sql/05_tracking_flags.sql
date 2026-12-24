-- Days on which an event is far below (or above) its usual level for the traffic of that day.
-- level = events per page_view; typical = median level of the 7 days before and after.
-- Days with zero events stay in the grid. Flag: level below half or above double the typical level.
WITH daily AS (
    SELECT
        PARSE_DATE('%Y%m%d', event_date) AS day,
        event_name,
        COUNT(*) AS events
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
    GROUP BY day, event_name
),

grid AS (
    SELECT
        d.day,
        e.event_name,
        d.page_views,
        IFNULL(x.events, 0) AS events,
        IFNULL(x.events, 0) / d.page_views AS level
    FROM (
        SELECT
            day,
            SUM(IF(event_name = 'page_view', events, 0)) AS page_views
        FROM daily
        GROUP BY day
    ) AS d
    CROSS JOIN (SELECT DISTINCT event_name FROM daily) AS e
    LEFT JOIN daily AS x ON x.day = d.day AND x.event_name = e.event_name
),

compared AS (
    SELECT
        g.day,
        g.event_name,
        ANY_VALUE(g.page_views) AS page_views,
        ANY_VALUE(g.events) AS events,
        ANY_VALUE(g.level) AS level,
        APPROX_QUANTILES(n.level, 2)[OFFSET(1)] AS typical
    FROM grid AS g
    JOIN
        grid
            AS n
        ON n.event_name = g.event_name AND n.day != g.day
            AND ABS(DATE_DIFF(n.day, g.day, DAY)) <= 7
    GROUP BY g.day, g.event_name
)

SELECT
    day,
    event_name,
    page_views,
    events,
    ROUND(typical * page_views, 1) AS expected_events,
    ROUND(SAFE_DIVIDE(level, typical), 2) AS ratio_to_typical
FROM compared
WHERE event_name NOT IN ('view_item_list', 'click', 'page_view')
    AND typical > 0 AND (level < 0.5 * typical OR level > 2 * typical)
ORDER BY day, event_name;
