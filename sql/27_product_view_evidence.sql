-- Which view_item events are product pages? Compares item rows, page title and page address.
WITH view_events AS (
    SELECT
        user_pseudo_id AS u,
        ARRAY_LENGTH(items) = 0 AS no_items,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'page_title'
        ) AS title,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'page_location'
        ) AS url
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name = 'view_item'
),

with_path AS (
    SELECT
        *,
        REGEXP_REPLACE(REGEXP_EXTRACT(url, r'^https?://[^/]+/([^?#]*)'), r'/$', '') AS path
    FROM view_events
)

SELECT
    no_items,
    title LIKE '%| Google Merchandise Store%' AS category_title,
    title IS NULL AS no_title,
    ARRAY_LENGTH(SPLIT(path, '/')) AS path_parts,
    REGEXP_EXTRACT(path, r'^([^/]*)') AS first_part,
    ENDS_WITH(path, '.html') OR path LIKE '%.axd' AS system_page,
    COUNT(*) AS events,
    COUNT(DISTINCT u) AS users,
    COUNT(DISTINCT path) AS paths,
    APPROX_TOP_COUNT(path, 4) AS top_paths,
    APPROX_TOP_COUNT(title, 3) AS top_titles
FROM with_path
GROUP BY 1, 2, 3, 4, 5, 6
HAVING events >= 300
ORDER BY events DESC;
