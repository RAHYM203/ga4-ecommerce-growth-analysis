-- How alike are the first sessions behind the rule for traffic that looks automated? A path is the full order of shopping steps in a session (letters in sql/41).
-- Compared with the other first sessions of 1 Nov to 15 Dec 2020 that began checkout. shared: the same path appears in at least one other session of the group.
WITH s AS (
  SELECT IF(user_key IN (SELECT user_key FROM ga4_growth.scripted_users), 'rule', 'other first sessions with checkout') AS kind,
    IFNULL(steps, '') AS steps
  FROM ga4_growth.sessions WHERE session_number = 1 AND day <= '20201215'
),
t AS (SELECT kind, steps, LENGTH(steps) > 80 AS long_path, COUNT(*) AS n FROM s
  WHERE kind = 'rule' OR steps LIKE '%K%' GROUP BY 1, 2, 3)
SELECT kind, IF(long_path, 'more than 80 steps', 'up to 80 steps') AS path_length, SUM(n) AS sessions, COUNT(*) AS different_paths,
  SUM(IF(n > 1, n, 0)) AS shared, MAX(n) AS most_common_path, SUM(IF(steps LIKE '%K%', n, 0)) AS with_checkout,
  SUM(IF(steps LIKE '%P%', n, 0)) AS with_payment
FROM t GROUP BY 1, 2 ORDER BY 1, 2;
