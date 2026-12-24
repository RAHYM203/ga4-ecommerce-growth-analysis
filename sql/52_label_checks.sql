-- Do device, country and channel labels behave like real ones? Raw counts for src/label_checks.py.
-- hour: UTC hour of the session start. scripted: traffic that looks automated, which means first sessions to
-- 15 December that opened the page of one cap (see docs/data_quality.md).
WITH cap AS (
    SELECT DISTINCT
        user_key,
        session_id
    FROM ga4_growth.session_products
    WHERE product = 'YouTube Twill Sandwich Cap Black'
        AND viewed
),

s AS (
    SELECT
        s.*,
        u.channel,
        EXTRACT(HOUR FROM TIMESTAMP_MICROS(start_ts)) AS hour,
        EXTRACT(DAYOFWEEK FROM TIMESTAMP_MICROS(start_ts)) IN (1, 7) AS weekend,
        session_number = 1 AND day <= '20201215' AND c.user_key IS NOT NULL AS scripted
    FROM ga4_growth.sessions AS s
    JOIN ga4_growth.users AS u USING (user_key)
    LEFT JOIN cap AS c USING (user_key, session_id)
)

SELECT
    d.label,
    d.value,
    s.hour,
    weekend,
    scripted,
    session_number = 1 AS new_session,
    has_gclid,
    day <= '20201215' AS to_15_dec,
    COUNT(*) AS sessions
FROM s, UNNEST([
        STRUCT('device' AS label, s.device AS value),
        ('country', IF(
            s.country IN (
                'United States',
                'India',
                'Canada',
                'United Kingdom',
                'France',
                'Spain',
                'China',
                'Taiwan',
                'Germany',
                'Italy',
                'Japan',
                'Australia'
            ),
            s.country, 'other'
        )),
        ('channel', s.channel)
    ]) AS d
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8
ORDER BY 1, 2, 3, 4, 5, 6, 7, 8;
