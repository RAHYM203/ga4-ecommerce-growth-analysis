-- Which time zone does event_date use?
SELECT
    COUNT(*) AS events,
    COUNTIF(event_date = FORMAT_DATE(
        '%Y%m%d',
        DATE(TIMESTAMP_MICROS(event_timestamp), 'UTC')
    )) AS matches_utc,
    COUNTIF(event_date = FORMAT_DATE('%Y%m%d', DATE(TIMESTAMP_MICROS(event_timestamp), 'America/Los_Angeles')))
        AS matches_pacific
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131';
