-- How alike are the first sessions behind the rule for traffic that looks automated?
-- A path is the full order of shopping steps in a session (letters in sql/41).
-- Compared with the other first sessions of 1 Nov to 15 Dec 2020 that began checkout.
-- shared: the same path appears in at least one other session of the group.
WITH first_sessions AS (
    SELECT
        IF(looks_automated, 'rule', 'other first sessions with checkout') AS kind,
        steps,
        has_checkout,
        has_payment
    FROM ga4_growth.funnel_sessions
    WHERE session_number = 1 AND day <= '20201215' AND (looks_automated OR has_checkout)
),

path_counts AS (
    SELECT
        kind,
        steps,
        has_checkout,
        has_payment,
        COUNT(*) AS sessions
    FROM first_sessions
    GROUP BY kind, steps, has_checkout, has_payment
)

SELECT
    kind,
    IF(LENGTH(steps) > 80, 'more than 80 steps', 'up to 80 steps') AS path_length,
    SUM(sessions) AS sessions,
    COUNT(*) AS different_paths,
    SUM(IF(path_counts.sessions > 1, path_counts.sessions, 0)) AS shared,
    MAX(path_counts.sessions) AS most_common_path,
    SUM(IF(has_checkout, path_counts.sessions, 0)) AS with_checkout,
    SUM(IF(has_payment, path_counts.sessions, 0)) AS with_payment
FROM path_counts
GROUP BY kind, path_length
ORDER BY kind, path_length;
