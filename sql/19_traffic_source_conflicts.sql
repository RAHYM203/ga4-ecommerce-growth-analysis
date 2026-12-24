-- traffic_source should be one fixed value per user (first acquisition). How often does it change,
-- and do the values conflict or only switch between a real value and a placeholder? Also device and country.
WITH users AS (
    SELECT
        user_pseudo_id AS u,
        COUNT(DISTINCT CONCAT(IFNULL(traffic_source.source, ''), '|', IFNULL(traffic_source.medium, ''))) AS pairs,
        COUNT(DISTINCT IF(traffic_source.source IN (
            '<Other>', '(data deleted)') OR traffic_source.medium IN (
            '<Other>',
            '(data deleted)'
        ), NULL,
        CONCAT(traffic_source.source, '|', traffic_source.medium))) AS real_pairs,
        COUNT(DISTINCT IF(traffic_source.medium IN ('<Other>', '(data deleted)'), NULL, traffic_source.medium))
            AS real_mediums,
        COUNT(DISTINCT device.category) AS devices,
        COUNT(DISTINCT geo.country) AS countries,
        COUNTIF(event_name = 'purchase') > 0 AS bought,
        SUM(IF(event_name = 'purchase', ecommerce.purchase_revenue_in_usd, 0)) AS revenue
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
    GROUP BY u
)

SELECT
    x.name AS user_group,
    COUNTIF(x.ok) AS users,
    ROUND(100 * COUNTIF(x.ok) / COUNT(*), 2) AS pct_users,
    COUNTIF(x.ok AND bought) AS purchasers,
    ROUND(100 * COUNTIF(x.ok AND bought) / COUNTIF(bought), 2) AS pct_purchasers,
    ROUND(SUM(IF(x.ok, revenue, 0)), 2) AS revenue_usd,
    ROUND(100 * SUM(IF(x.ok, revenue, 0)) / SUM(revenue), 2) AS pct_revenue
FROM users, UNNEST([
        STRUCT('0 all users' AS name, TRUE AS ok), ('1 several source and medium pairs', pairs > 1),
        ('2 no fully real pair', real_pairs = 0), ('3 exactly one real pair', real_pairs = 1),
        ('4 two or more real pairs', real_pairs > 1),
        ('5 no real medium', real_mediums = 0), ('6 exactly one real medium', real_mediums = 1),
        ('7 two or more real mediums', real_mediums > 1),
        ('8 several device categories', devices > 1), ('9 several countries', countries > 1)
    ]) AS x
GROUP BY user_group
ORDER BY user_group;
