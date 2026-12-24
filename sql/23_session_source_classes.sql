-- Each session in exactly one class, by the best source evidence it holds, per month.
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_date,
        event_name,
        ecommerce.purchase_revenue_in_usd AS rev,
        (
            SELECT AS STRUCT
                MAX(IF(key = 'ga_session_id', value.int_value, NULL)) AS sid,
                MAX(IF(key = 'source', value.string_value, NULL)) AS source,
                MAX(IF(key = 'medium', value.string_value, NULL)) AS medium,
                COUNTIF(key = 'gclid') > 0 AS gclid
            FROM UNNEST(event_params)
        ).*
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),

session_flags AS (
    SELECT
        u,
        sid,
        SUBSTR(MIN(event_date), 1, 6) AS month,
        LOGICAL_OR(gclid) AS gclid,
        LOGICAL_OR(source IS NOT NULL) AS any_source,
        LOGICAL_OR(
            source NOT IN ('<Other>', '(data deleted)', '(direct)')
            AND NOT CONTAINS_SUBSTR(source, 'googlemerchandisestore')
        ) AS external,
        LOGICAL_OR(source = '(direct)') AS direct,
        LOGICAL_OR(source IN ('<Other>', '(data deleted)')) AS placeholder,
        LOGICAL_OR(medium = 'cpc') AS cpc,
        LOGICAL_OR(source = 'google' AND medium = 'organic') AS organic,
        LOGICAL_OR(event_name = 'purchase') AS bought,
        SUM(IF(event_name = 'purchase', rev, 0)) AS revenue
    FROM event_rows
    GROUP BY u, sid
)

SELECT
    month,
    CASE
        WHEN external THEN '1 external source'
        WHEN direct THEN '2 direct'
        WHEN placeholder THEN '3 only placeholder'
        WHEN any_source THEN '4 only own site'
        WHEN gclid THEN '5 no source, gclid key only'
        ELSE '6 nothing'
    END AS class,
    COUNT(*) AS sessions,
    ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY month), 2) AS pct_sessions,
    COUNTIF(bought) AS purchase_sessions,
    ROUND(SUM(revenue), 2) AS revenue_usd_all_events,
    COUNTIF(gclid) AS with_gclid_key,
    COUNTIF(cpc) AS with_cpc_medium,
    COUNTIF(gclid AND cpc) AS gclid_and_cpc,
    COUNTIF(gclid AND organic) AS gclid_and_google_organic
FROM (
    SELECT
        session_flags.* EXCEPT (month),
        m AS month
    FROM session_flags, UNNEST([month, 'all']) AS m
)
GROUP BY month, class
ORDER BY month, class;
