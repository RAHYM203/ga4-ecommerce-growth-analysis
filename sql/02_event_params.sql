-- Parameter keys per event name, the value types they use, and one example value.
SELECT
    event_name,
    p.key,
    COUNT(*) AS n,
    COUNTIF(p.value.string_value IS NOT NULL) AS n_string,
    COUNTIF(p.value.int_value IS NOT NULL) AS n_int,
    COUNTIF(p.value.float_value IS NOT NULL) AS n_float,
    COUNTIF(p.value.double_value IS NOT NULL) AS n_double,
    SUBSTR(
        MIN(COALESCE(p.value.string_value, CAST(p.value.int_value AS STRING), CAST(p.value.double_value AS STRING))), 1,
        80
    ) AS min_value,
    SUBSTR(
        MAX(COALESCE(p.value.string_value, CAST(p.value.int_value AS STRING), CAST(p.value.double_value AS STRING))), 1,
        80
    ) AS max_value
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`, UNNEST(event_params) AS p
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
GROUP BY event_name, p.key
ORDER BY event_name, p.key;
