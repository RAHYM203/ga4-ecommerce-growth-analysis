# Decisions

Each choice, with the reason. Evidence is in [data_quality.md](data_quality.md).

| Date | Decision | Reason |
|---|---|---|
| 2026-12-21 | An order is one distinct full `transaction_id` event parameter, first record only | The `ecommerce` field is shortened, misses early November and merges some orders |
| 2026-12-21 | Revenue is `ecommerce.purchase_revenue_in_usd`, without tax | It is complete for every order with an ID and matches item revenue |
| 2026-12-21 | Revenue analysis covers 1 November to 25 January | Most purchases after that have no revenue |
| 2026-12-21 | Cart analysis covers 26 November to 25 January | `add_to_cart` was barely recorded before |
| 2026-12-21 | Blank purchases count as buying sessions but not as revenue | They are on the order completed page but hold no amount |
| 2026-12-21 | A session is `user_pseudo_id` plus `ga_session_id` | The session ID alone is shared by some users |
| 2026-12-21 | Funnels count sessions, not events | Checkout events per session changed over time |
| 2026-12-21 | `begin_checkout` and `add_shipping_info` are one step | They happen in the same sessions |
| 2026-12-21 | A product page view is a `view_item` event without items | Events with many items are category lists |
| 2026-12-21 | Acquisition source is `traffic_source` on the user's first event, with hidden values shown as unknown | The field changes for some users |
| 2026-12-21 | Large orders are kept | They look plausible and nothing marks them as errors |
| 2026-12-21 | No tables are created in BigQuery | Sandbox storage is limited |
