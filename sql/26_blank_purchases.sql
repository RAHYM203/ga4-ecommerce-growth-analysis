-- Purchase events without an order ID and revenue: share by day, device, browser, system and country, before
-- and after 26 January.
WITH purchase_rows AS (
    SELECT
        event_date,
        device.category AS device,
        device.web_info.browser AS browser,
        device.operating_system AS os,
        geo.country AS country,
        IFNULL(ecommerce.purchase_revenue_in_usd, 0) = 0 AS blank,
        IF(event_date <= '20210125', '1 Nov to 25 Jan', '26 to 31 Jan') AS period
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name = 'purchase'
)

SELECT
    period,
    d.dimension,
    d.value,
    COUNT(*) AS purchase_events,
    COUNTIF(blank) AS blank_events,
    ROUND(100 * COUNTIF(blank) / COUNT(*), 2) AS pct_blank
FROM purchase_rows, UNNEST([
        STRUCT('all' AS dimension, 'all' AS value), ('day', event_date), ('device', device), ('browser', browser),
        ('system', os),
        ('country', IF(country IN ('United States', 'India', 'Canada'), country, 'other'))
    ]) AS d
GROUP BY period, d.dimension, d.value
ORDER BY d.dimension, period, d.value;
