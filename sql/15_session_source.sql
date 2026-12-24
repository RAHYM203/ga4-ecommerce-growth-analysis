-- Can a session source be read from event_params? One row per kind of evidence; a session can count in
-- several rows.
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_name,
        ecommerce.purchase_revenue_in_usd AS rev,
        (
            SELECT AS STRUCT
                MAX(IF(key = 'ga_session_id', value.int_value, NULL)) AS sid,
                MAX(IF(key = 'source', value.string_value, NULL)) AS source,
                MAX(IF(key = 'medium', value.string_value, NULL)) AS medium,
                MAX(IF(key = 'campaign', value.string_value, NULL)) AS campaign,
                COUNTIF(key = 'gclid') > 0 AS gclid_key,
                COUNTIF(key = 'gclid' AND value.string_value IS NOT NULL) > 0 AS gclid_value,
                MAX(IF(key = 'page_referrer', value.string_value, NULL)) AS referrer
            FROM UNNEST(event_params)
        ).*
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),

session_flags AS (
    SELECT
        u,
        sid,
        LOGICAL_OR(source IS NOT NULL) AS any_source,
        LOGICAL_OR(medium IS NOT NULL) AS any_medium,
        LOGICAL_OR(campaign IS NOT NULL) AS any_campaign,
        LOGICAL_OR(source NOT IN ('<Other>', '(data deleted)')) AS real_source,
        LOGICAL_OR(
            source NOT IN ('<Other>', '(data deleted)', '(direct)')
            AND NOT CONTAINS_SUBSTR(source, 'googlemerchandisestore')
        ) AS external_source,
        LOGICAL_OR(CONTAINS_SUBSTR(source, 'googlemerchandisestore')) AS self_referral,
        LOGICAL_OR(event_name = 'session_start' AND source IS NOT NULL) AS source_on_session_start,
        LOGICAL_OR(gclid_key) AS gclid_key,
        LOGICAL_OR(gclid_value) AS gclid_value,
        LOGICAL_OR(referrer IS NOT NULL) AS any_referrer,
        LOGICAL_OR(NOT CONTAINS_SUBSTR(referrer, 'googlemerchandisestore')) AS external_referrer,
        COUNT(DISTINCT CONCAT(source, '|', IFNULL(medium, ''))) > 1 AS several_sources,
        LOGICAL_OR(event_name = 'purchase') AS bought,
        SUM(IF(event_name = 'purchase', rev, 0)) AS revenue
    FROM event_rows
    GROUP BY u, sid
)

SELECT
    x.name AS evidence,
    COUNTIF(x.ok) AS sessions,
    ROUND(100 * COUNTIF(x.ok) / COUNT(*), 2) AS pct_sessions,
    COUNTIF(x.ok AND bought) AS purchase_sessions,
    ROUND(100 * COUNTIF(x.ok AND bought) / COUNTIF(bought), 2) AS pct_purchase_sessions,
    ROUND(SUM(IF(x.ok, revenue, 0)), 2) AS revenue_usd
FROM session_flags, UNNEST([
        STRUCT('00 all sessions' AS name, TRUE AS ok), ('01 any source value', any_source),
        ('02 any medium value', any_medium),
        ('03 any campaign value', any_campaign), ('04 source that is not a placeholder', real_source),
        ('05 external, non-direct source', external_source),
        ('06 own site as source', self_referral), ('07 source on session_start', source_on_session_start),
        ('08 gclid key present', gclid_key),
        ('09 gclid value readable', gclid_value), ('10 any page_referrer', any_referrer),
        ('11 external page_referrer', external_referrer),
        ('12 several source and medium pairs', several_sources), ('13 no source value', NOT any_source),
        ('14 no source value and no gclid key', NOT any_source AND NOT gclid_key)
    ]) AS x
GROUP BY evidence
ORDER BY evidence;
