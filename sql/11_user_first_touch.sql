-- Per user: is there a true first visit in the period, and is traffic_source stable?
WITH users AS (
    SELECT
        user_pseudo_id AS u,
        COUNTIF(event_name = 'first_visit') AS first_visits,
        MIN(IF(event_name = 'first_visit', event_timestamp, NULL)) AS first_visit_ts,
        MIN(user_first_touch_timestamp) AS touch_ts,
        COUNT(DISTINCT user_first_touch_timestamp) AS touch_values,
        COUNT(DISTINCT CONCAT(
            IFNULL(traffic_source.source, 'NULL'), '|', IFNULL(traffic_source.medium, 'NULL'), '|',
            IFNULL(traffic_source.name, 'NULL')
        )) AS sources,
        COUNTIF(traffic_source.source IN (
            '<Other>',
            '(data deleted)'
        ) OR traffic_source.source IS NULL) = COUNT(*) AS never_a_real_source,
        COUNTIF(event_name = 'purchase') AS purchases,
        SUM(IF(event_name = 'purchase', ecommerce.purchase_revenue_in_usd, 0)) AS revenue
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
    GROUP BY u
),

flags AS (
    SELECT
        *,
        first_visits > 0 AS has_event,
        DATE(TIMESTAMP_MICROS(touch_ts), 'UTC') BETWEEN '2020-11-01' AND '2021-01-31' AS touch_in_period
    FROM users
)

SELECT
    COUNT(*) AS users,
    COUNTIF(has_event) AS users_with_first_visit,
    COUNTIF(first_visits > 1) AS users_with_several_first_visits,
    COUNTIF(touch_ts IS NULL) AS users_without_first_touch,
    COUNTIF(touch_values > 1) AS users_with_several_first_touch,
    COUNTIF(touch_in_period) AS users_first_touch_in_period,
    COUNTIF(has_event AND touch_in_period) AS both,
    COUNTIF(has_event AND NOT IFNULL(touch_in_period, FALSE)) AS event_only,
    COUNTIF(NOT has_event AND touch_in_period) AS touch_only,
    COUNTIF(NOT has_event AND NOT IFNULL(touch_in_period, FALSE)) AS neither,
    COUNTIF(ABS(first_visit_ts - touch_ts) <= 1000000) AS agree_within_1s,
    COUNTIF(ABS(first_visit_ts - touch_ts) > 86400000000) AS differ_over_24h,
    COUNTIF(sources > 1) AS users_with_several_sources,
    COUNTIF(never_a_real_source) AS users_without_real_source,
    COUNTIF(purchases > 0) AS purchasers,
    COUNTIF(purchases > 0 AND sources > 1) AS purchasers_with_several_sources,
    COUNTIF(purchases > 0 AND never_a_real_source) AS purchasers_without_real_source,
    COUNTIF(purchases > 0 AND has_event) AS purchasers_with_first_visit,
    ROUND(SUM(revenue), 2) AS revenue_usd,
    ROUND(SUM(IF(sources > 1, revenue, 0)), 2) AS revenue_several_sources,
    ROUND(SUM(IF(never_a_real_source, revenue, 0)), 2) AS revenue_without_real_source,
    ROUND(SUM(IF(has_event, revenue, 0)), 2) AS revenue_with_first_visit
FROM flags;
