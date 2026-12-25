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
| 2026-12-21 | No tables are created in BigQuery during the audit | Sandbox storage is limited |
| 2026-12-21 | The funnel window starts on 26 November | Daily `add_to_cart` sessions jump from 80 on 25 November to 287 on the 26th and stay near that level; 25 November is a partial day ([51](../sql/51_cart_signal_by_day.sql)) |
| 2026-12-21 | The cart step is an `add_to_cart` event or a basket page view | `add_to_cart` never fires on product pages ([30](../sql/30_cart_signal_pages.sql)) |
| 2026-12-21 | Tied events are put in funnel order | A tie then never breaks a funnel; the audit found no tie between payment and purchase |
| 2026-12-21 | Main channel rule: first event in the period. Alternative: first known channel | The first event is closest to acquisition; the alternative shows how much hidden values matter |
| 2026-12-21 | The store's own site as source is Unattributable | It says nothing about where the user came from |
| 2026-12-21 | Users whose traffic looks automated are left out of the analysis | They exaggerate the payment problem; the rule does not look at the outcome ([54](../sql/54_scripted_sessions.sql)) |
| 2026-12-21 | No ranking of channels, countries or devices | The labels fail outside checks: ad clicks (first sessions) and browser language ([52](../sql/52_label_checks.sql), [53](../sql/53_language_and_system.sql)) |
| 2026-12-21 | Opportunity uses relative lifts of 2%, 5% and 10% and a quality discount | There is no experiment to measure them, so they are stated as assumptions |
| 2026-12-21 | The test is planned per user (browser), not per session | A browser must always see the same version, so it is the unit that is randomised |
| 2026-12-21 | Test eligibility at the sign-in page means opening it straight from the basket | Most views of this page come from the menu or other pages, not from checkout ([58](../sql/58_signin_context.sql)) |
| 2026-12-21 | Test traffic: 25 December to 18 January as cautious case, 26 November to 18 January as optimistic case | Next quarter follows the holidays; 18 January leaves 7 days of follow-up before revenue goes missing |
| 2026-12-21 | The first funnel step is a recorded product view; opened addresses are shown next to it | Many address visits are landings on one page. The choice changes the rate but not the conclusion ([62](../sql/62_product_view_recording.sql)) |
| 2026-12-21 | The purchase safety rule is one-sided with a limit of 3.5 points | The first rule stopped a harmless change in 43% of simulated tests ([test_plan.py](../src/test_plan.py)) |
| 2026-12-21 | Seven narrow tables in the `ga4_growth` dataset | Later queries become almost free; sandbox tables expire after 60 days and can be rebuilt from SQL files 40 to 47 |
| 2026-12-22 | Check the live site and the tracking first; the test is a conditional second step | Guest checkout may already exist, the checkout click is not recorded, and the test can miss a loss larger than its gain ([plan](ab_test_plan.md)) |
| 2026-12-22 | The business sets the purchase limit from a weekly loss it can accept | 3.5 points is only the smallest limit that 12 weeks can check |
| 2026-12-24 | The funnel rules live in one view, [48](../sql/48_view_funnel_sessions.sql) | Several queries repeated the same patterns, so a change could have missed one. The rerun queries gave the saved results |
| 2026-12-25 | The main counts are repeated from a public copy of the raw events with separate code ([independent_recount.py](../src/independent_recount.py)) | Anyone can check them without a Google account. The copy was made by someone else, so it is a check and not a source |
| 2026-12-25 | The cost limit of the test is its expected value ($1,659), not the gain after a success ($2,148) | The cost is paid even if the test fails. The review of 25 December found the contradiction |
| 2026-12-25 | The cart rate stays 26.2% and an estimate for unrecorded carts stands next to it | The estimate rests on an assumption about habits; the conclusion is the same with it |
| 2026-12-25 | Retention by first-visit week is a finding of its own | Cohorts from November and December differ clearly in the first week |
