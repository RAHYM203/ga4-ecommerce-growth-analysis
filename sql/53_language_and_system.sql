-- Second check on country and device labels, per user: does language follow country, and does the operating
-- system follow the device type?
-- ANY_VALUE is safe for country: no user has more than one (sql/19). Users with several device types are left out.
WITH user_labels AS (
    SELECT
        user_pseudo_id,
        ANY_VALUE(geo.country) AS country,
        ANY_VALUE(device.category) AS device_type,
        COUNT(DISTINCT device.category) AS device_types,
        ANY_VALUE(device.operating_system) AS system,
        MAX(device.language) AS language,
        ANY_VALUE(device.mobile_brand_name) AS brand
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
    GROUP BY user_pseudo_id
)

SELECT
    'country and language' AS pair,
    IF(
        country IN (
            'United States',
            'India',
            'Canada',
            'United Kingdom',
            'France',
            'Spain',
            'China',
            'Taiwan',
            'Germany',
            'Italy',
            'Japan'
        ),
        country,
        'other'
    ) AS a,
    IFNULL(language, 'NULL') AS b,
    COUNT(*) AS users
FROM user_labels
WHERE device_types = 1
GROUP BY 1, 2, 3
UNION ALL
SELECT
    'device and system',
    device_type,
    system,
    COUNT(*) AS users
FROM user_labels
WHERE device_types = 1
GROUP BY 1, 2, 3
UNION ALL
SELECT
    'device and brand',
    device_type,
    IFNULL(brand, 'NULL'),
    COUNT(*) AS users
FROM user_labels
WHERE device_types = 1
GROUP BY 1, 2, 3
ORDER BY 1, 2, 4 DESC, 3;
