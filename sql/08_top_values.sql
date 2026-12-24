-- The ten most common values of each device, geo and traffic_source field.
SELECT
    f.field,
    f.value,
    COUNT(*) AS events,
    COUNT(DISTINCT user_pseudo_id) AS users
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`, UNNEST([
        STRUCT('device.category' AS field, device.category AS value),
        ('device.operating_system', device.operating_system), ('device.language', device.language),
        ('device.mobile_brand_name', device.mobile_brand_name), ('device.web_info.browser', device.web_info.browser),
        ('geo.continent', geo.continent), ('geo.country', geo.country), ('geo.region', geo.region),
        ('geo.city', geo.city), ('geo.metro', geo.metro),
        ('traffic_source.source', traffic_source.source), ('traffic_source.medium', traffic_source.medium),
        ('traffic_source.name', traffic_source.name)
    ]) AS f
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
GROUP BY f.field, f.value
QUALIFY ROW_NUMBER() OVER (PARTITION BY f.field ORDER BY COUNT(*) DESC) <= 10
ORDER BY f.field, events DESC;
