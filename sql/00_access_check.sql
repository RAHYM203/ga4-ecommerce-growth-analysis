-- Prove that the full date range is readable.
SELECT
    COUNT(*) AS events,
    COUNT(DISTINCT _TABLE_SUFFIX) AS daily_tables,
    MIN(_TABLE_SUFFIX) AS first_day,
    MAX(_TABLE_SUFFIX) AS last_day
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131';
