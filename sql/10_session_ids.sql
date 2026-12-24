-- Missing IDs, and whether ga_session_id is unique on its own or only together with user_pseudo_id.
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_date,
        event_name,
        event_timestamp AS ts,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_number'
        ) AS snum
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
),

sessions AS (
    SELECT
        u,
        sid,
        COUNT(*) AS events,
        COUNT(DISTINCT event_date) AS days,
        COUNT(DISTINCT snum) AS numbers,
        COUNTIF(event_name = 'session_start') AS starts,
        COUNTIF(event_name = 'page_view') AS page_views,
        COUNTIF(u IS NULL) AS no_user,
        COUNTIF(sid IS NULL) AS no_session,
        MAX(ts) - MIN(ts) AS span,
        COUNT(*) OVER (PARTITION BY sid) AS users_with_this_id
    FROM event_rows
    GROUP BY u, sid
)

SELECT
    SUM(events) AS events,
    SUM(no_user) AS events_without_user,
    SUM(no_session) AS events_without_session_id,
    COUNT(DISTINCT u) AS users,
    COUNT(DISTINCT sid) AS distinct_ga_session_id,
    COUNT(*) AS user_session_pairs,
    COUNT(DISTINCT IF(users_with_this_id > 1, sid, NULL)) AS session_ids_shared_by_users,
    COUNTIF(users_with_this_id > 1) AS sessions_with_a_shared_id,
    COUNTIF(days > 1) AS sessions_over_two_or_more_dates,
    COUNTIF(numbers > 1) AS sessions_with_several_numbers,
    COUNTIF(starts = 0) AS sessions_without_session_start,
    COUNTIF(starts > 1) AS sessions_with_several_starts,
    COUNTIF(page_views = 0) AS sessions_without_page_view,
    COUNTIF(span > 86400000000) AS sessions_longer_than_24h
FROM sessions;
