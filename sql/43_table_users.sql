-- One row per user_pseudo_id. channel = traffic_source on the user's first event in the period (main rule).
-- channel_alt = the first known channel on any event of the user, if there is one (alternative rule).
-- Hidden mediums and the store's own site are Unattributable. Ties are broken by event name, source and medium.
CREATE OR REPLACE TABLE ga4_growth.users AS
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_timestamp AS ts,
        event_date,
        event_name,
        device.category AS device,
        geo.country AS country,
        s,
        m,
        CASE
            WHEN CONTAINS_SUBSTR(s, 'googlemerchandisestore') THEN 'Unattributable'
            WHEN m = 'organic' THEN 'Organic search'
            WHEN m = 'cpc' THEN 'Paid search'
            WHEN m = 'referral' THEN 'Referral'
            WHEN m = '(none)' THEN 'Direct'
            ELSE 'Unattributable'
        END AS channel
    FROM (
        SELECT
            *,
            traffic_source.source AS s,
            traffic_source.medium AS m
        FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
        WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
    )
)

SELECT
    FARM_FINGERPRINT(u) AS user_key,
    MIN(event_date) AS first_day,
    MIN(IF(event_name = 'first_visit', event_date, NULL)) AS first_visit_day,
    MIN(IF(event_name = 'first_visit', ts, NULL)) AS first_visit_ts,
    ARRAY_AGG(device ORDER BY ts, device LIMIT 1)[OFFSET(0)] AS device,
    ARRAY_AGG(country ORDER BY ts, country LIMIT 1)[OFFSET(0)] AS country,
    ARRAY_AGG(channel ORDER BY ts, event_name, s, m LIMIT 1)[OFFSET(0)] AS channel,
    ARRAY_AGG(channel ORDER BY channel = 'Unattributable', ts, event_name, s, m LIMIT 1)[OFFSET(0)] AS channel_alt
FROM event_rows
GROUP BY u;
