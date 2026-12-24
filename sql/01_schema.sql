-- Every column and nested field in the daily tables, and how many of the 92 tables have it.
SELECT
    field_path,
    data_type,
    COUNT(DISTINCT table_name) AS tables
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS`
WHERE table_name BETWEEN 'events_20201101' AND 'events_20210131'
GROUP BY field_path, data_type
ORDER BY field_path, data_type;
