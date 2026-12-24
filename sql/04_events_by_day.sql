-- Events and users per day and event name. Also shows whether event_date matches the table date.
SELECT
    event_date,
    event_name,
    COUNT(*) AS events,
    COUNT(DISTINCT user_pseudo_id) AS users,
    COUNTIF(event_date != _TABLE_SUFFIX) AS date_mismatch
FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
GROUP BY event_date, event_name
ORDER BY event_date, event_name;
