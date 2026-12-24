-- Raw view: every event of eight buying sessions in December, to see how events follow each other.
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_timestamp AS ts,
        event_name,
        ARRAY_LENGTH(items) AS n_items,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'page_location'
        ) AS url,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'page_title'
        ) AS title,
        (
            SELECT STRING_AGG(CONCAT(item_name, ' x', IFNULL(CAST(quantity AS STRING), '-')), ' ; ' LIMIT 3)
            FROM UNNEST(items)
        ) AS item_names
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX = '20201210'
)

SELECT
    DENSE_RANK() OVER (ORDER BY FARM_FINGERPRINT(u)) AS session_no,
    FORMAT_TIMESTAMP('%T', TIMESTAMP_MICROS(ts)) AS time,
    ts,
    event_name,
    n_items,
    url,
    title,
    item_names
FROM event_rows
QUALIFY COUNTIF(event_name = 'purchase') OVER (PARTITION BY u, sid) = 1
    AND COUNTIF(event_name = 'add_to_cart') OVER (PARTITION BY u, sid) BETWEEN 1 AND 4
    AND COUNT(*) OVER (PARTITION BY u, sid) < 70
ORDER BY session_no, ts LIMIT 260;
