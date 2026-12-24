-- Buying rate of sessions with and without a Google click ID, by number of events in the session.
-- 26 Nov 2020 to 25 Jan 2021, without the traffic that looks automated.
SELECT
    CASE
        WHEN events <= 10 THEN '1 to 10'
        WHEN events <= 30 THEN '11 to 30'
        WHEN events <= 100 THEN '31 to 100'
        ELSE 'more than 100'
    END AS events_in_session,
    has_gclid,
    COUNT(*) AS sessions,
    COUNTIF(has_purchase) AS buying_sessions
FROM ga4_growth.funnel_sessions
WHERE in_funnel_period AND NOT looks_automated
GROUP BY events_in_session, has_gclid
ORDER BY events_in_session, has_gclid;
