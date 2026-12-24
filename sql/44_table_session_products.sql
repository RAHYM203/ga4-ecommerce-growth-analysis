-- One row per session and product name: product page viewed, quick-added from a list, in checkout, bought.
-- Items are grouped to this grain, so a session never counts a product twice.
-- bought and revenue use only the first record of each order. A quick add is an add_to_cart item with a quantity;
-- when no item has a quantity the added product is unknown and the event is left out.
-- category: a broad group from every category under which the item name was ever listed.
CREATE OR REPLACE TABLE ga4_growth.session_products AS
WITH event_rows AS (
    SELECT
        user_pseudo_id AS u,
        event_timestamp AS ts,
        event_date,
        event_name,
        items,
        (
            SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id'
        ) AS sid,
        IF(
            event_name = 'view_item' AND ARRAY_LENGTH(items) = 0,
            (
                SELECT REPLACE(value.string_value, 'The Google Merchandise Store/', '') FROM UNNEST(event_params)
                WHERE key = 'page_title'
            ),
            NULL
        ) AS title,
        IF(
            event_name = 'purchase',
            (
                SELECT NULLIF(NULLIF(COALESCE(value.string_value, CAST(value.int_value AS STRING)), ''), '(not set)')
                FROM UNNEST(event_params)
                WHERE key = 'transaction_id'
            ),
            NULL
        ) AS order_id
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN '20201101' AND '20210131'
        AND event_name IN ('view_item', 'add_to_cart', 'begin_checkout', 'purchase')
),

with_first_order AS (
    SELECT
        *,
        order_id IS NOT NULL AND ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY ts) = 1 AS is_order
    FROM event_rows
),

rows_by_product AS (
    SELECT
        u,
        sid,
        event_date,
        event_name,
        is_order,
        title AS product,
        CAST(NULL AS STRING) AS cat,
        CAST(NULL AS INT64) AS quantity,
        CAST(NULL AS FLOAT64) AS item_revenue
    FROM with_first_order
    WHERE title IS NOT NULL
    UNION ALL
    SELECT
        u,
        sid,
        event_date,
        event_name,
        is_order,
        i.item_name,
        i.item_category,
        i.quantity,
        i.item_revenue_in_usd
    FROM with_first_order, UNNEST(items) AS i
    WHERE i.item_name NOT IN ('', '(not set)')
),

labelled AS (
    SELECT
        *,
        LOGICAL_OR(REGEXP_CONTAINS(cat, r'Drinkware|Mugs|Bottles')) OVER p AS c_drink,
        LOGICAL_OR(REGEXP_CONTAINS(cat, r'Bags|Backpacks|Totes')) OVER p AS c_bags,
        LOGICAL_OR(REGEXP_CONTAINS(cat, r'Stationery|Office|Notebooks|Writing|Stickers')) OVER p AS c_stationery,
        LOGICAL_OR(REGEXP_CONTAINS(cat, r'Apparel|T-Shirts|Hats|Socks|Outerwear')) OVER p AS c_apparel,
        LOGICAL_OR(cat IS NOT NULL) OVER p AS c_any
    FROM rows_by_product WINDOW p AS (PARTITION BY product)
)

SELECT
    FARM_FINGERPRINT(u) AS user_key,
    sid AS session_id,
    MIN(event_date) AS day,
    product,
    ANY_VALUE(CASE
        WHEN c_drink THEN 'Drinkware'
        WHEN c_bags THEN 'Bags'
        WHEN c_stationery THEN 'Stationery'
        WHEN c_apparel THEN 'Apparel'
        WHEN c_any THEN 'Other'
        ELSE 'Unknown'
    END) AS category,
    LOGICAL_OR(event_name = 'view_item' AND cat IS NULL AND quantity IS NULL AND item_revenue IS NULL) AS viewed,
    LOGICAL_OR(event_name = 'add_to_cart' AND quantity > 0) AS quick_added,
    LOGICAL_OR(event_name = 'begin_checkout') AS in_checkout,
    LOGICAL_OR(event_name = 'purchase' AND is_order) AS bought,
    SUM(IF(is_order, item_revenue, 0)) AS revenue
FROM labelled
GROUP BY u, sid, product
HAVING viewed OR quick_added OR in_checkout OR bought;
