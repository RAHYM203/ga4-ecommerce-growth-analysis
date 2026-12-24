-- Revenue fields: missing, zero, outliers, currency, and order totals against item totals, tax and shipping.
WITH purchase_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_date,
        event_timestamp AS ts,
        items,
        ecommerce AS o,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid,
        (
            SELECT COALESCE(value.string_value, CAST(value.int_value AS STRING)) FROM UNNEST(event_params)
            WHERE key = 'transaction_id'
        ) AS full_id,
        (
            SELECT COALESCE(value.double_value, value.float_value, value.int_value) FROM UNNEST(event_params)
            WHERE key = 'value'
        ) AS value,
        (
            SELECT COALESCE(value.double_value, value.float_value, value.int_value) FROM UNNEST(event_params)
            WHERE key = 'tax'
        ) AS tax,
        (
            SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'currency'
        ) AS currency
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131' AND event_name = 'purchase'
),

purchase_amounts AS (
    SELECT
        *,
        IFNULL(o.purchase_revenue_in_usd, 0) AS rev,
        IFNULL(o.transaction_id, '') IN ('', '(not set)') AS no_id,
        (SELECT SUM(item_revenue_in_usd) FROM UNNEST(items)) AS item_rev,
        (SELECT SUM(price_in_usd * quantity) FROM UNNEST(items)) AS price_qty,
        (SELECT SUM(quantity) FROM UNNEST(items)) AS item_qty
    FROM purchase_rows
)

SELECT
    COUNT(*) AS purchase_events,
    COUNTIF(o.purchase_revenue_in_usd IS NULL) AS revenue_null,
    COUNTIF(o.purchase_revenue_in_usd = 0) AS revenue_zero,
    COUNTIF(rev = 0 AND no_id) AS no_revenue_and_no_id,
    COUNTIF(rev > 0 AND no_id) AS revenue_but_no_id,
    COUNTIF(rev = 0 AND NOT no_id) AS id_but_no_revenue,
    COUNTIF(o.purchase_revenue_in_usd < 0) AS revenue_negative,
    COUNTIF(currency = 'USD') AS currency_usd,
    COUNTIF(currency IS NULL) AS currency_null,
    COUNTIF(o.purchase_revenue != o.purchase_revenue_in_usd) AS local_differs_from_usd,
    COUNTIF(rev != ROUND(rev)) AS revenue_with_cents,
    COUNTIF(value IS NOT NULL) AS value_present,
    COUNTIF(ABS(rev - value) > 1) AS revenue_vs_value_over_1,
    COUNTIF(value IS NULL AND rev > 0) AS revenue_without_value,
    COUNTIF(value > 0 AND rev = 0) AS value_without_revenue,
    ROUND(SUM(rev), 2) AS revenue_usd,
    ROUND(SUM(value), 2) AS value_usd,
    ROUND(SUM(item_rev), 2) AS item_revenue_usd,
    ROUND(SUM(price_qty), 2) AS price_x_quantity_usd,
    COUNTIF(rev > 0 AND IFNULL(item_rev, 0) = 0) AS revenue_without_item_revenue,
    ROUND(SUM(IF(IFNULL(item_rev, 0) = 0, rev, 0)), 2) AS revenue_usd_without_item_revenue,
    COUNTIF(item_rev > 0 AND rev = item_rev) AS item_equal,
    COUNTIF(item_rev > 0 AND ABS(rev - item_rev) BETWEEN 0.001 AND 2) AS item_within_2,
    COUNTIF(item_rev > 0 AND item_rev - rev > 2) AS item_more_by_over_2,
    COUNTIF(item_rev > 0 AND rev - item_rev > 2) AS item_less_by_over_2,
    ROUND(SUM(IF(item_rev - rev > 2, item_rev - rev, 0)), 2) AS item_excess_usd,
    ROUND(SUM(IF(item_rev > 0 AND rev - item_rev > 2, rev - item_rev, 0)), 2) AS item_shortfall_usd,
    COUNTIF(rev > 0 AND o.total_item_quantity != item_qty) AS quantity_differs,
    COUNTIF(o.tax_value_in_usd IS NOT NULL) AS tax_present,
    ROUND(SUM(o.tax_value_in_usd), 2) AS tax_usd,
    ROUND(SUM(tax), 2) AS tax_param_usd,
    COUNTIF(rev > 0 AND ABS(rev - item_rev - o.tax_value_in_usd) <= 1 AND o.tax_value_in_usd > 2)
        AS revenue_looks_tax_inclusive,
    COUNTIF(o.shipping_value_in_usd IS NOT NULL) AS shipping_present,
    COUNTIF(o.refund_value_in_usd IS NOT NULL) AS refund_present,
    APPROX_QUANTILES(NULLIF(rev, 0), 100 IGNORE NULLS)[OFFSET(50)] AS median_order,
    APPROX_QUANTILES(NULLIF(rev, 0), 100 IGNORE NULLS)[OFFSET(95)] AS p95_order,
    APPROX_QUANTILES(NULLIF(rev, 0), 100 IGNORE NULLS)[OFFSET(99)] AS p99_order,
    MAX(rev) AS max_order,
    COUNTIF(rev >= 500) AS orders_500_plus,
    SUM(IF(rev >= 500, rev, 0)) AS revenue_500_plus
FROM purchase_amounts;
