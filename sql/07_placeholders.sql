-- NULLs and placeholder values in device, geo and traffic_source fields.
-- One row per field and kind of value; "total" is the whole field. Revenue is purchase_revenue_in_usd.
WITH long AS (
    SELECT
        f.field,
        user_pseudo_id,
        event_name = 'purchase' AS is_purchase,
        IF(event_name = 'purchase', ecommerce.purchase_revenue_in_usd, 0) AS revenue,
        CASE
            WHEN f.value IS NULL THEN 'NULL'
            WHEN f.value = '' THEN 'empty'
            WHEN f.value IN ('<Other>', '(not set)', '(data deleted)') THEN f.value
            ELSE 'real value'
        END AS kind
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`, UNNEST([
            STRUCT('device.category' AS field, device.category AS value),
            ('device.operating_system', device.operating_system), ('device.language', device.language),
            ('device.mobile_brand_name', device.mobile_brand_name),
            ('device.web_info.browser', device.web_info.browser),
            ('geo.continent', geo.continent), ('geo.country', geo.country), ('geo.region', geo.region),
            ('geo.city', geo.city), ('geo.metro', geo.metro),
            ('traffic_source.source', traffic_source.source), ('traffic_source.medium', traffic_source.medium),
            ('traffic_source.name', traffic_source.name)
        ]) AS f
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),

counts AS (
    SELECT
        field,
        IF(GROUPING(kind) = 1, 'total', kind) AS value_kind,
        COUNT(*) AS events,
        COUNT(DISTINCT user_pseudo_id) AS users,
        COUNTIF(is_purchase) AS purchases,
        SUM(revenue) AS revenue
    FROM long
    GROUP BY GROUPING SETS ((field, kind), (field))
)

SELECT
    field,
    value_kind,
    events,
    users,
    purchases,
    ROUND(revenue, 2) AS revenue_usd,
    ROUND(100 * events / MAX(events) OVER (PARTITION BY field), 2) AS pct_events,
    ROUND(100 * users / MAX(users) OVER (PARTITION BY field), 2) AS pct_users,
    ROUND(100 * purchases / MAX(purchases) OVER (PARTITION BY field), 2) AS pct_purchases,
    ROUND(100 * revenue / MAX(revenue) OVER (PARTITION BY field), 2) AS pct_revenue
FROM counts
ORDER BY field, events DESC;
