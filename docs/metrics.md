# Metrics

Data: Google's obfuscated GA4 sample from the Google Merchandise Store. Dates are UTC. The README, memo and dashboard say "visit" for a session.

**Windows.** Orders, revenue and channels: 1 November 2020 to 25 January 2021 (86 days).
Funnel and products: 26 November 2020 to 25 January 2021 (61 days). The reasons are in [decisions.md](decisions.md).

| Metric | Formula | Grain | Main caveat |
|---|---|---|---|
| User | Distinct `user_pseudo_id` | Browser or device | Not a person; one person can be several users |
| New user | Has a `first_visit` event in the period | User | Cleared cookies or a new device look new |
| Session | Distinct `user_pseudo_id` and `ga_session_id` | Session, dated by its first event | `ga_session_id` alone is not unique |
| New session | `ga_session_number` = 1 | Session | Same caveat as new user |
| Order | Distinct full `transaction_id` parameter, first record | Order | 450 purchases without an ID are left out |
| Buying session | Has a `purchase` event | Session | Includes purchases without ID and revenue |
| Revenue | Sum of `purchase_revenue_in_usd` over orders | Order | Before refunds, without tax, whole dollars. Funnel figures date an order by the start of its session |
| Average order value | Revenue / orders | Order | Large orders move small groups |
| Session conversion rate | Buying sessions / sessions | Session | Sessions of one user are related, so intervals are clustered by user |
| User conversion rate | Users with an order / users | User | Users who arrive late have less time to buy |
| Revenue per user | Revenue / users | User | Very skewed, so intervals are bootstrapped |
| Product view (recorded) | `view_item` event without items | Event | List views are excluded. About half of the product page visits have no such event ([data_quality.md](data_quality.md), problem 12) |
| Cart | `add_to_cart` event or basket page view | Session | A basket page view can be an empty basket. A product added on its own page is missed if the basket is never opened |
| Funnel step rate | Sessions reaching this step in order / sessions reaching the previous step | Session | Tied events count as in order |
| Channel | See below | User | A large part is hidden, and among first sessions values behave as if assigned independently of ad clicks |
| Cohort | Users whose `first_visit` falls in the same week, Monday to Sunday | User | Only users with a `first_visit` event |
| Retention, week n | Cohort users with a session 7n to 7n+6 days after their first visit / cohort users | User | Only weeks fully observed for the whole cohort |

## Traffic that looks automated

The funnel, channel, retention and product results leave out users whose first session opened the page of the YouTube Twill Sandwich Cap Black up to 15 December.
Many of them repeat the same long path ([data_quality.md](data_quality.md), problem 10). The definitions table below still includes them; the final funnel is in [findings.md](findings.md).

## Channel rule

Each user gets exactly one channel, from `traffic_source` on the user's first event in the period.
Ties are broken by event name, source and medium.

1. Source is the store's own site: Unattributable.
2. Medium `organic`: Organic search. `cpc`: Paid search. `referral`: Referral. `(none)`: Direct.
3. Anything else, including hidden values: Unattributable.

**Alternative rule:** the first known channel on any event of the user. Unattributable only if there is none.
Built in [43_table_users.sql](../sql/43_table_users.sql).

## Funnel definitions

Same window, 26 November to 25 January, 248,669 sessions, 3,373 of them buying sessions. Steps must happen in time order.

| Definition | Product view | Cart | Checkout | Payment | Purchase |
|---|---|---|---|---|---|
| **Main: product page, then `add_to_cart` or basket page** | 28,683 | 8,246 | 4,383 | 2,719 | 2,064 |
| Literal: product page, then `add_to_cart` only | 28,683 | 4,362 | 1,816 | 1,514 | 1,209 |
| Any `view_item`, then `add_to_cart` only | 50,255 | 13,620 | 4,843 | 3,432 | 2,560 |
| Product page address opened, then `add_to_cart` or basket page | 51,081 | 9,433 | 4,850 | 3,095 | 2,339 |
| Any product or list view, then `add_to_cart` or basket page | 69,403 | 17,138 | 6,750 | 4,446 | 3,266 |

The main funnel holds 61.2% of buying sessions and the literal one 35.8%. Many customers add products
straight from a list, so they never open a product page. Source: [50](../sql/50_funnel_definitions.sql).

## Tables

Built once in the BigQuery sandbox, from SQL files [41](../sql/41_table_sessions.sql) to [47](../sql/47_table_scripted_users.sql). The view funnel_sessions ([48](../sql/48_view_funnel_sessions.sql)) adds the funnel rules to the sessions table.

| Table | One row per | Rows |
|---|---|---|
| sessions | User and session ID | 360,129 |
| orders | Order | 4,918 |
| users | User | 270,154 |
| session_products | Session and product | 162,655 |
| product_pages | Session and product page address | 177,212 |
| scripted_users | User left out of the analysis | 2,378 |

Table shop_events has one row per page view, product view, cart or purchase event ([45](../sql/45_table_shop_events.sql)). It serves only the test plan.

Tests: [test_tables.py](../tests/test_tables.py) checks keys, dates, joins, totals against the audit, segment sums and funnel order.
