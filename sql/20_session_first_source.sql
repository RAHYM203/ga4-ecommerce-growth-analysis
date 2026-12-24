-- The first source and medium recorded in each session, by month. Own-site referrals are skipped if another
-- source exists.
-- traffic_source on the user's first session is shown beside it as a check.
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_date,
        event_name,
        event_timestamp AS ts,
        ecommerce.purchase_revenue_in_usd AS rev,
        CONCAT(traffic_source.source, ' / ', traffic_source.medium) AS user_source,
        (
            SELECT AS STRUCT
                MAX(IF(key = 'ga_session_id', value.int_value, NULL)) AS sid,
                MAX(IF(key = 'ga_session_number', value.int_value, NULL)) AS snum,
                CONCAT(
                    MAX(IF(key = 'source', value.string_value, NULL)), ' / ',
                    IFNULL(MAX(IF(key = 'medium', value.string_value, NULL)), 'NULL')
                ) AS src,
                COUNTIF(key = 'gclid') > 0 AS gclid
            FROM UNNEST(event_params)
        ).*
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),

session_sources AS (
    SELECT
        u,
        sid,
        SUBSTR(MIN(event_date), 1, 6) AS month,
        MAX(snum) AS snum,
        LOGICAL_OR(gclid) AS gclid,
        ARRAY_AGG(src IGNORE NULLS ORDER BY CONTAINS_SUBSTR(src, 'googlemerchandisestore'), ts LIMIT 1
        )[SAFE_OFFSET(0)] AS src,
        ARRAY_AGG(user_source IGNORE NULLS ORDER BY ts LIMIT 1)[SAFE_OFFSET(0)] AS user_source,
        LOGICAL_OR(event_name = 'purchase') AS bought,
        SUM(IF(event_name = 'purchase', rev, 0)) AS revenue
    FROM event_rows
    GROUP BY u, sid
)

SELECT
    month,
    IFNULL(src, 'no source value') AS session_source,
    COUNT(*) AS sessions,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY month), 2) AS pct_of_month,
    COUNTIF(gclid) AS with_gclid_key,
    COUNTIF(bought) AS purchase_sessions,
    ROUND(SUM(revenue), 2) AS revenue_usd,
    COUNTIF(snum = 1) AS first_sessions,
    COUNTIF(snum = 1 AND src = user_source) AS first_sessions_matching_traffic_source,
    APPROX_TOP_COUNT(IF(snum = 1, user_source, NULL), 1)[SAFE_OFFSET(0)].value AS most_common_traffic_source
FROM session_sources
GROUP BY month, session_source
QUALIFY ROW_NUMBER() OVER (PARTITION BY month ORDER BY COUNT(*) DESC) <= 12
ORDER BY month, sessions DESC;
