# Can this data be trusted?

This is an audit of Google's obfuscated GA4 sample from the Google Merchandise Store
(`bigquery-public-data.ga4_obfuscated_sample_ecommerce`), 1 November 2020 to 31 January 2021.
"Obfuscated" means that Google replaced or removed some values before publishing.
In this data `user_pseudo_id` is a browser or device, not a person. "User" below always means that.

**Short answer:** good enough for orders and revenue from 1 November to 25 January, and for cart analysis from
26 November to 25 January if the basket page is used as a cart signal (problem 9). Traffic that looks automated must be removed first (problem 10), and product views are recorded for only about half of the product page visits (problem 12).
Channel, device and country labels fail simple checks, so groups cannot be compared (problem 11). Profit, return on ad spend and seasonality cannot be answered.

## Headline totals

| Measure | Value | Source |
|---|---|---|
| Events | 4,295,584 | [10](../sql/10_session_ids.sql) |
| Days with data | 92 of 92 | [00](../sql/00_access_check.sql) |
| Users | 270,154 | [10](../sql/10_session_ids.sql) |
| Sessions (user and session ID together) | 360,129 | [10](../sql/10_session_ids.sql) |
| Purchase events | 5,692 | [12](../sql/12_purchase_ids.sql) |
| Purchasers | 4,419 | [12](../sql/12_purchase_ids.sql) |
| Revenue, every purchase event | $362,165 | [12](../sql/12_purchase_ids.sql) |
| **Orders, recommended definition** | **4,918** | [16](../sql/16_order_definitions.sql) |
| **Revenue, recommended definition** | **$340,145** | [16](../sql/16_order_definitions.sql) |

## Problems that matter most

### 1. add_to_cart was barely recorded before 26 November
- **What:** 4 cart events were recorded on 1-15 November and 1,740 on 16-25 November, with none at all on 21-24 November. From 26 November to 25 January there were 54,090.
- **Affected:** no purchase session on 1-15 November has a cart event (100.0% without one). The share is 84.5% on 16-25 November and 23.7% from 26 November to 25 January. These two early periods hold $111,321 of revenue, counting every purchase event.
- **Treatment:** use 26 November to 25 January for anything about carts.
- **Could it change a conclusion?** Yes. Over the full period, cart abandonment and "bought without a cart" would be badly wrong.
- **Source:** [04](../sql/04_events_by_day.sql), [18](../sql/18_session_steps_by_day.sql), [tracking periods](../src/summarise_periods.py). `select_item` also starts only on 23 November ([04](../sql/04_events_by_day.sql)).

### 2. Purchases lost their revenue and IDs from 26 January
- **What:** 232 of the 282 purchase events on 26-31 January have no revenue and no order ID. All 232 are on the order completed page, so they look like real orders whose details were not recorded.
- **Affected:** recorded revenue for these six days is only $2,193. Another 218 blank purchases are spread over the earlier days, 184 of them after 25 November.
- **Treatment:** end revenue analysis on 25 January. Keep blank purchases when counting sessions that bought; leave them out of revenue and average order value.
- **Could it change a conclusion?** Yes. Without this cut, late January looks like a collapse in sales.
- **Source:** [06](../sql/06_ecommerce_fields_by_day.sql), [17](../sql/17_purchase_repeats_and_blanks.sql).

### 3. The usual order ID field is shortened and often missing
- **What:** `ecommerce.transaction_id` holds only the last six digits of the order ID. The full ID is in the `transaction_id` event parameter, sometimes stored as text and sometimes as a number. All 4,786 events that have both confirm this.
- **Affected:** 906 purchase events have no short ID. For 456 of them, worth $31,817, the full ID exists as a number. 15 short IDs each cover several different orders.
- **Treatment:** use the full ID, reading both the text and the number value.
- **Could it change a conclusion?** Yes. The short ID misses 467 orders and $31,945, mostly from 1-11 November.
- **Source:** [12](../sql/12_purchase_ids.sql), [13](../sql/13_purchase_revenue.sql), [16](../sql/16_order_definitions.sql).

### 4. Some orders are recorded more than once
- **What:** 324 purchase events repeat an earlier full order ID, 295 of them within one minute. A repeated ID always has the same user, day and revenue.
- **Similar orders with another ID:** 251 orders up to 25 January (5.2%, $9,860 or 2.9% of revenue, 92 users) have the same user and amount as an order at most 30 minutes earlier. They may be real split orders, so they are kept. Without them there would be 4,617 orders and an average of $71.06.
- **Affected:** $22,020, or 6.1% of raw revenue.
- **Treatment:** keep the first record of each full ID.
- **Could it change a conclusion?** It changes totals, and any small segment that happens to hold several repeats.
- **Source:** [12](../sql/12_purchase_ids.sql), [17](../sql/17_purchase_repeats_and_blanks.sql), [64](../sql/64_similar_orders.sql).

### 5. The session source is missing or unusable for most sessions
- **What:** `event_params` holds a source for some sessions. Every session falls into one class:

| Best evidence in the session | Sessions | Share | Purchase sessions |
|---|---|---|---|
| External source, such as google | 114,617 | 31.83% | 2,020 |
| Direct | 38,070 | 10.57% | 427 |
| Only a hidden value (`<Other>`, `(data deleted)`) | 56,265 | 15.62% | 1,111 |
| Only the store's own site | 55,859 | 15.51% | 1,289 |
| No source, but a Google click ID key | 38,568 | 10.71% | 0 |
| Nothing | 56,750 | 15.76% | 1 |

- **Affected:** 26.47% of sessions have no source value, but only 1 of the 4,848 purchase sessions is among them. Conversion rates by session source would therefore probably be too high for the named channels.
- **Paid search is under-labelled:** 59,680 sessions carry a Google click ID key (`gclid`, value removed), but only 182 of these are labelled `cpc`, and 15,762 are labelled google / organic. In all, 8,011 sessions are labelled `cpc`, so 7,829 of them have no click ID key. A click ID normally means a Google ad click. The removed values make this impossible to confirm.
- **Treatment:** no conversion rate or revenue ranking by session source without showing the missing share. Do not present google / organic as free traffic.
- **Could it change a conclusion?** Yes, any conclusion about channels.
- **Source:** [15](../sql/15_session_source.sql), [23](../sql/23_session_source_classes.sql). No external `page_referrer` value survives ([15](../sql/15_session_source.sql)).

### 6. The first acquisition source is not stable
- **What:** `traffic_source` should be one fixed value per user, but 42,260 users (15.64%) have several. For 20,224 users, two or more fully readable values conflict.
- **Affected:** 71.87% of purchasers have several values, and they hold 79.15% of raw revenue. The conflicting group alone holds 53.98%.
- **Treatment:** use the value on the user's first event in the period. On that basis 63.46% of users have a known source and medium, and 12.57% a known medium only. The rest are unattributable: 5.46% show the store's own site and 18.51% a hidden medium. Together those two hold 28.52% of revenue under the recommended order definition.
- **Could it change a conclusion?** Yes. Results by acquisition channel depend on which value is chosen, so test any finding with another rule.
- **Source:** [19](../sql/19_traffic_source_conflicts.sql), [24](../sql/24_acquisition_source.sql).

### 7. view_item is mostly category lists, not product pages
- **What:** 56.89% of the 386,068 `view_item` events contain 12 or more products, and most of these are on category pages. The 37.35% with no item data have product names as their most common page titles, so they look like the real product page views. The page addresses confirm it: all but one of the 144,192 events without items are on addresses that never show a list.
- **Affected:** any "viewed a product" step, and product view counts from `items`.
- **Treatment:** treat events without items as product page views and read the product from the page title. Treat events with many items as list impressions.
- **Could it change a conclusion?** Yes. Counting every `view_item` overstates product interest and makes product conversion look too low.
- **Source:** [22](../sql/22_view_item_shape.sql), [27](../sql/27_product_view_evidence.sql), [30](../sql/30_cart_signal_pages.sql). Google does not document this behaviour.

### 8. begin_checkout is not a separate step, and its event count drifts
- **What:** 11,106 sessions have `begin_checkout` and 11,105 have `add_shipping_info`; they are almost the same sessions. In 3,354 of 4,848 purchase sessions shipping is recorded first. Checkout events per checkout session rise from 1.92 (1-15 November) to 4.19 (26 November to 25 January).
- **Affected:** all checkout steps.
- **Treatment:** count sessions, never events, and treat the two as one step. `add_payment_info` is a usable next step.
- **Could it change a conclusion?** Yes. Event counts would show a false rise in checkouts, and there is no real drop-off between the two steps.
- **Source:** [21](../sql/21_event_order.sql), [tracking periods](../src/summarise_periods.py).

### 9. add_to_cart never fires on product pages
- **What:** all 58,543 `add_to_cart` events happened on list pages, the home page or search results. None happened on a product page address, although those pages had 209,555 page views. A customer who adds a product from its own page leaves no cart event.
- **Affected:** this explains most purchases without a cart event. The basket page was viewed in 4,843 of the 4,848 purchase sessions, and it was recorded in every week.
- **Treatment:** a session reached the cart if it has an `add_to_cart` event or a basket page view.
- **Could it change a conclusion?** Yes. With `add_to_cart` alone, the step from product page to cart measures a tracking gap, not customers. The data cannot show which product was added from a product page.
- **Source:** [30](../sql/30_cart_signal_pages.sql), [51](../sql/51_cart_signal_by_day.sql).

### 10. Traffic that looks automated inflates product pages, carts and checkouts
- **What:** from 1 November to 15 December, about 53 first sessions a day opened the page of one product, the YouTube Twill Sandwich Cap Black. Afterwards it was about 4 a day. Many of these sessions share the same path with others, even paths of more than 80 steps. There are 580 different paths, so it is not proven that one script made them.
- **Affected:** 2,378 users with 2,540 sessions. They make up 27.4% of checkout sessions up to 15 December, but only 21 orders and $2,126.
- **Treatment:** leave these users out of all funnel, channel, retention and product results. The rule looks only at the product page, never at checkout or purchase. The order totals above still include them.
- **Could it change a conclusion?** Yes. With them, 62.0% of main-funnel checkouts reach payment; without them, 78.4%.
- **Source:** [47](../sql/47_table_scripted_users.sql), [54](../sql/54_scripted_sessions.sql), [68](../sql/68_scripted_paths.sql), [55](../sql/55_funnel_without_scripts.sql), [analysis_funnel.py](../src/analysis_funnel.py).

### 11. Channel, country and device labels fail simple checks
- **What:** the labels do not behave like real ones. First sessions with a Google ad click ID are labelled paid search as often as others (5.41% against 5.43%). Browser language does not follow country (p = 0.08). The traffic from problem 10 has the same device, country and channel mix as normal visitors (p = 0.73, 0.42 and 0.79).
- **Affected:** every breakdown by `traffic_source`, `geo` or `device`. Hour of day is also flat, between 4.07% and 4.24% of sessions in every hour.
- **What still holds:** the channel label is linked to earlier visits. 8.6% of Unattributable users were seen before, against 3.0% of organic search users. Device type fits the operating system. So the labels are not random in every way, but they do not show the real source, country or device mix.
- **Treatment:** no ranking of these groups. The breakdowns are shown only next to these checks.
- **Could it change a conclusion?** Yes. Equal results for mobile and desktop say nothing about the real store.
- **Source:** [52](../sql/52_label_checks.sql), [53](../sql/53_language_and_system.sql), [66](../sql/66_labels_and_first_visit.sql), [label_checks.py](../src/label_checks.py). Google does not say how it obfuscated these fields, so the cause is not known. The evidence is weakest for device: it rests only on the traffic from problem 10, and device passes the check against the operating system. Counts are in [findings.md](findings.md), finding 5.

### 12. Many product page visits have no recorded view
- **What:** from 26 November to 25 January, 49,976 sessions opened a product page address, but only 27,580 have a `view_item` event for a product page. 22,396 have none.
- **One page stands out:** 15,776 of the 22,396 are on the Google Dino Game Tee page. 15,583 of these sessions landed on a product page and 15,259 opened nothing else. They average about 1 engagement event, against 14 in sessions with a recorded view. This looks like one link, a campaign or automated visits. The data cannot tell which.
- **The other 6,620** are spread over many products, mostly apparel. 14.6% of them reach the cart, against 27.5% of sessions with a recorded view and without this page.
- **Affected:** the first step of the funnel and every product view count.
- **Treatment:** the main funnel says "recorded product view" and the findings show the other counts next to it. Product comparisons count opened addresses and leave the Dino Game Tee out.
- **Could it change a conclusion?** It changes the size: 16.8% to 27.0% of these sessions reach the cart. It does not change the conclusion that most do not.
- **Source:** [46](../sql/46_table_product_pages.sql), [62](../sql/62_product_view_recording.sql), [robustness.py](../src/robustness.py). Why the event is missing is not known.

## Purchases without ID and revenue

450 purchase events have neither. 232 fall on 26-31 January and 218 on earlier days.

- **When:** the first is on 10 November. The 218 are spread over 62 of the 86 days, but not evenly (p < 0.001 after Holm correction). The worst earlier day is 30 December with 15 of 37 purchases.
- **Device and browser:** no sign of clustering. The blank share is 3.82% on desktop, 4.29% on mobile and 4.85% on tablet. Holm-corrected p-values are 0.63 for device and 0.47 for browser.
- **Country:** India is higher, with 6.29% against 4.36% for the United States (p = 0.04 for all country groups after correction). This is weak evidence.
- **Reading:** clustering by day but not by device or browser fits a recording problem on the site's side. The data cannot prove it.
- **If all 450 counted as orders:** the order count would rise from 4,918 to 5,368 and the average order would fall from $69.16 to $63.37, because these purchases add no revenue. For 1 November to 25 January it would be 5,086 orders and $66.45 instead of 4,868 and $69.42.
- **Source:** [26](../sql/26_blank_purchases.sql), [chi-square test with permutation p-values](../src/blank_purchase_test.py).

## Smaller problems

| Problem | Size | Treatment | Changes a conclusion? | Source |
|---|---|---|---|---|
| `ga_session_id` is not unique alone | 9,906 IDs are shared by several users, touching 20,490 sessions | Always join it with `user_pseudo_id` | Only if ignored | [10](../sql/10_session_ids.sql) |
| Missing user or session ID | 0 events | None | No | [10](../sql/10_session_ids.sql) |
| Sessions without `session_start` | 5,272 | Count sessions from IDs, not from `session_start` | No | [10](../sql/10_session_ids.sql) |
| `event_date` is in UTC, not US time | All events match UTC | Avoid firm claims about local days or hours | Only for time of day | [25](../sql/25_event_date_timezone.sql) |
| Events sharing a user and timestamp with another event | 2,450,237 | Do not rely on order between tied events; no purchase ties with payment | No for the main steps | [21](../sql/21_event_order.sql) |
| Purchase with no earlier `view_item` in the session | 3.72% of purchase events, $12,493 | Do not require every step | No | [14](../sql/14_steps_before_purchase.sql) |
| Purchase with no earlier `begin_checkout` or `add_payment_info` | 0.05% each, $0 | None | No | [14](../sql/14_steps_before_purchase.sql) |
| City not set | 41.8% of events, 42.05% of revenue | Do not analyse cities | Yes, for cities | [07](../sql/07_placeholders.sql) |
| Region not set | 9.39% of events, 8.67% of revenue | Show as unknown | No | [07](../sql/07_placeholders.sql) |
| Country not set | 0.75% of events, 0.43% of revenue | Show as unknown | No | [07](../sql/07_placeholders.sql) |
| Metro area | 100% not set | Do not use | No | [07](../sql/07_placeholders.sql) |
| Language NULL | 42.58% of events, 52.34% of revenue | Do not use | Yes, for language | [07](../sql/07_placeholders.sql) |
| Browser hidden | 2.66% of events, 2.05% of revenue | Show as other | No | [07](../sql/07_placeholders.sql) |
| Users on several device categories | 1.55% of users, 17.86% of revenue | See problem 11 | No | [19](../sql/19_traffic_source_conflicts.sql) |
| Review page after payment is recorded for only part of the visits | 43.5% of payment sessions show it, but 73.5% buy | Do not use the review page as a funnel step | No | [56](../sql/56_checkout_pages.sql) |
| Item coupon | Never set | Use the order `coupon` parameter if needed | No | [09](../sql/09_item_placeholders.sql) |
| Item placeholders in purchases | 448 of 16,003 item rows, no revenue | Leave out | No | [09](../sql/09_item_placeholders.sql) |

`device.category` is always filled ([07](../sql/07_placeholders.sql)), but see problem 11.

## Order definitions compared

| Definition | Orders | Revenue | Comment |
|---|---|---|---|
| Every purchase event | 5,692 | $362,165 | Counts repeats twice |
| Short ID, missing IDs dropped | 4,451 | $308,200 | Loses early November |
| **Full ID, first record** | **4,918** | **$340,145** | **Recommended** |
| Full ID, or user and session when missing | 5,329 | $340,145 | Adds 411 orders with no revenue |
| One order per user and session | 4,848 | $318,790 | Merges separate orders in one session |

Limited to 1 November to 25 January, the recommended definition gives 4,868 orders from 4,023 purchasers and $337,952,
an average of $69.42 per order. Source: [16](../sql/16_order_definitions.sql).

## Revenue fields

Source: [13](../sql/13_purchase_revenue.sql).

- All purchases are in USD. No revenue is NULL or negative; 450 events have zero revenue, and all 450 also lack an order ID.
- Revenue is rounded to whole dollars. The `value` parameter keeps cents and totals $362,203.66, so rounding does not matter in total.
- Item revenue totals $362,110 against $362,165 at order level. Only 7 purchase events differ by more than $2. Product revenue can be used.
- Tax ($29,943) is recorded separately and is not part of revenue. Shipping and refunds are never recorded, so revenue is before refunds.
- The median order is about $48 and the largest is $1,530. 26 purchase events of $500 or more hold $19,356 (5.3% of raw revenue). They look plausible and are kept, but averages for small groups can swing.

## New users

- 257,314 users have a `first_visit` event, and 257,304 have a first touch time in the period. The two agree for all but 10 users.
- 12,840 users (4.8%) have neither, so they were first seen earlier or their first visit was not recorded. 4,433 users have no first touch time at all.
- "New" means a new browser or device. A returning customer on another device counts as new.
- Source: [11](../sql/11_user_first_touch.sql).

## Comparison with public figures

These figures came from outside this project, without a checked source. The totals of this audit were computed first.

| Measure | Public figure | This audit | Difference |
|---|---|---|---|
| Users | 270,154 | 270,154 | None |
| Purchase events | 5,692 | 5,692 | None |
| Purchasers | 4,419 | 4,419 | None |
| Distinct transaction IDs | 4,452 | 4,452 | None, but one of them is the text "(not set)" and IDs are the shortened ones |
| Revenue | about $362,000 | $362,165 | None, but it includes $22,020 of repeats |

Source: [12](../sql/12_purchase_ids.sql).

## Verdict

**Can answer**
- How many orders, how much revenue and what average order value the store recorded from 1 November to 25 January.
- Which products and product groups brought that revenue.
- Where sessions stop between cart, checkout, payment and purchase, from 26 November to 25 January.
- How new and returning browsers differ within the period.

**Can answer only with a warning**
- How product page views lead to purchases: only after separating list views from product pages, and only for recorded views (problem 12).

**Cannot answer**
- Profit, margin or return on ad spend: there are no costs.
- Net sales after returns: refunds are not recorded.
- Whether a trend is seasonal: there are three months, all around the holidays, and no earlier year.
- Which channel, country or device performs better: the labels fail simple checks (problem 11).
- Reliable conversion rates by session source, or the true size of paid search.
- Customer lifetime value or behaviour of real people across devices.
- Why something happened. This data can suggest what to test, not prove a cause.

## Not checked

- Whether blank purchases were paid orders. The store's order system is not public.
- Why tracking changed on the dates above. The data shows when, not why.
- How closely the obfuscated data matches the real store.
