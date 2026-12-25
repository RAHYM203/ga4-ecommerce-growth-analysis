# Findings

Data: Google's obfuscated GA4 sample from the Google Merchandise Store. The figures describe the sample, not the true performance of the store. "User" means a browser or device, not a person.
Unless stated otherwise, the window is 26 November 2020 to 25 January 2021 (61 days) and traffic that looks automated is left out (finding 1).
Intervals are 95% and come from 2,000 bootstrap samples of users with a fixed seed. Comparisons are Holm-corrected.
Money is for the observed window only and is never annualised. Definitions are in [metrics.md](metrics.md). The README, memo and dashboard say "visit" for a session.

## Main funnel

Sessions that did each step in time order. Tied events count as in order; counting only cart signals strictly later than the product view gives the same cart sessions ([69](../sql/69_tie_order_check.sql)). "Product view" means a recorded `view_item` event for a product page.

| Step | Sessions | Share of previous step | 95% interval |
|---|---|---|---|
| All sessions | 247,496 | | |
| Product view recorded | 27,580 | 11.1% | 11.0% to 11.3% |
| Reached the cart | 7,231 | 26.2% | 25.6% to 26.8% |
| Began checkout | 3,442 | 47.6% | 46.4% to 48.8% |
| Entered payment | 2,697 | 78.4% | 77.0% to 79.7% |
| Bought | 2,051 | 76.0% | 74.5% to 77.8% |

![Visits that reached each step](charts/funnel.png)

From product view to purchase: 7.4% (7.1% to 7.8%). The store had 3,359 buying sessions in total. The others added products
straight from a list or did not follow this order.

**This count misses many product page visits.** Another 22,396 sessions opened a product page address, but no view was recorded ([data_quality.md](data_quality.md), problem 12).
15,776 of them are on one page, the Google Dino Game Tee, and look like landings from one link, not like shopping. The share that reaches the cart depends on who is counted:

| Who is counted | Sessions | Reached the cart |
|---|---|---|
| Recorded product view (main) | 27,580 | 26.2% |
| Recorded product view, without sessions on the Dino Game Tee page | 25,944 | 27.0% |
| Every product page address opened | 49,976 | 16.8% |
| Every address, without sessions on the Dino Game Tee page | 32,564 | 24.9% |

Under every definition most of these sessions do not go on to the cart. Steps after the cart hardly change.

**This count also misses some carts.** `add_to_cart` is never recorded on product pages, so a visitor who adds a product there and never opens the basket counts as lost.
Adds from a list are recorded and show how common that is: 23.6% of sessions with such an add after a product view never opened the basket afterwards, and 31.7% of all sessions with an add.
If the 3,349 sessions with a basket page but no recorded add had the same habit, 30.0% to 31.9% reached the cart, not 26.2%, and 39.2% to 41.7% of carts went on to checkout, not 47.6%.
The product page still loses the most sessions. By share, the two steps come closer: if a cart before the view counts too, cart to checkout can be about as large a loss. The estimate uses a public copy of the events ([independent_recount.py](../src/independent_recount.py), [results](../results/hidden_carts.csv)). It treats every basket page as a product added on its own page, but some baskets were empty.

At user level, steps may be spread over several sessions: 23,068 users had a recorded product view and 2,218 of them completed the path (9.6%).
This is higher than the session rate because some people return to finish.

Source: [55](../sql/55_funnel_without_scripts.sql), [62](../sql/62_product_view_recording.sql), [analysis_funnel.py](../src/analysis_funnel.py), [robustness.py](../src/robustness.py).

## 1. Traffic that looks automated exaggerated the payment problem

**Fact.** From 1 November to 15 December, about 53 first sessions a day opened the page of the same cap, against about 4 a day afterwards.
These 2,378 users made 27.4% of all checkout sessions up to 15 December but only 21 orders ($2,126).
With them, 62.0% of main-funnel checkouts reach payment. Without them, 78.4% do.

Their first sessions are unusually alike, but not all the same:

| First sessions, 1 November to 15 December | Sessions | Different paths | Share their path with another one | Reached payment |
|---|---|---|---|---|
| Under the rule, all | 2,378 | 580 | 1,975 (83.1%) | 24 |
| Under the rule, more than 80 steps | 1,058 | 418 | 786 (74.3%) | 3 |
| Other sessions with checkout, more than 80 steps | 98 | 98 | 0 | 87 |

A path is the full order of shopping steps in a session. One path of more than 80 steps appears 73 times.

**Interpretation.** This looks like automated traffic, and the text below calls it that. None of the 98 other long sessions shares its path with another one. But 580 different paths do not fit one fixed script. It may be one program with changing steps, or several sources. The data cannot show which.
It exaggerates the payment leak: 1,664 checkouts stop before payment with it and 745 without it, so 55% of them come from this traffic. The remaining leak is real: 21.6% of checkouts.

![Step rates with and without the automated traffic](charts/automated_traffic.png)

**Recommendation.** Filter this traffic before measuring checkout. Do not start a payment redesign because of the raw funnel.

**What the rule changes:**

| Measure | All traffic | Without the automated traffic |
|---|---|---|
| Sessions | 248,669 | 247,496 |
| Product view recorded | 28,683 | 27,580 |
| Reached the cart | 8,246 (28.7%) | 7,231 (26.2%) |
| Began checkout | 4,383 (53.2%) | 3,442 (47.6%) |
| Entered payment | 2,719 (62.0%) | 2,697 (78.4%) |
| Bought | 2,064 (75.9%) | 2,051 (76.0%) |
| Buying sessions, any path | 3,373 | 3,359 |
| Orders, 1 November to 25 January | 4,868 | 4,847 |
| Revenue, 1 November to 25 January | $337,952 | $335,826 |

Revenue hardly changes (0.6%). The step rates in the middle of the funnel change a lot.

**What the rule costs.** It looks only at the product page, not at the outcome, so it also removes some normal visitors.
Three estimates from the same page after the pattern stopped give 185, 234 and 308 of the 2,378 removed first sessions (8% to 13%):
the same number a day as afterwards, the same share of product page visits, and the same share without checkout.
Most of the 21 removed orders probably belong to these visitors.

The rule was written after the payment problem was seen, so it is not independent of that finding. Three things limit the risk: it does not use the outcome, both versions are shown, and its cost is estimated.

**Confidence: high** that the pattern is not normal shopping; medium on what it is.
Source: [47](../sql/47_table_scripted_users.sql), [54](../sql/54_scripted_sessions.sql), [60](../sql/60_daily_funnel.sql), [61](../sql/61_rule_cost.sql), [68](../sql/68_scripted_paths.sql), [rule_effect.py](../src/rule_effect.py).

## 2. Most visits end before checkout

**Fact.** 73.8% of sessions with a recorded product view did not go on to the cart. If a cart before the first view counts too, 1,376 more sessions reached it: 31.2% instead of 26.2%, so 68.8% did not.
Of the 7,231 that went on, 52.4% did not begin checkout. After that, about three in four continue at each step.
Of all 20,573 sessions with a cart, with or without a recorded product view before it, 70.9% did not begin checkout.
Of the 6,712 sessions that went from the basket to the sign-in page, 36.5% did not reach the name and address form: 43.4% for new visitors and 29.7% for returning visitors.
That count includes people who opened the sign-in page later, for example from the menu. In 5,877 sessions the first view of this page came straight from the basket; 32.2% of these did not reach the form.
Another 1,697 sessions reached the form without opening the sign-in page first.

**Money.** Extra revenue in the 61 days if one step rate improved:

| Leak | Sessions at the step | Low | Base | High | Sampling interval of base |
|---|---|---|---|---|---|
| Product page to cart | 27,580 | $727 | $3,633 | $10,898 | $3,406 to $3,858 |
| Cart to checkout | 20,573 | $1,142 | $5,712 | $17,137 | $5,391 to $6,047 |
| Checkout to payment | 5,980 | $1,137 | $5,686 | $17,058 | $5,365 to $6,001 |
| Payment to purchase | 4,566 | $953 | $4,766 | $14,298 | $4,482 to $5,065 |

*Formula:* sessions at the step x step rate x lift x later rate x (1 - share who buy anyway) x quality x revenue per buying session ($72.96).

- *Lift:* the step rate rises by 2%, 5% or 10% of itself. This is an assumption, not a measurement. For comparison, the step rates moved more than 5% between most weeks.
- *Buy anyway:* measured. Between 2.9% and 22.2% of leavers ordered later in the window, and they are taken out.
- *Quality:* recovered visitors are assumed to finish at 25%, 50% or 75% of the usual later rate, because they were less determined than existing buyers.
- The steps after the cart use every session that reached the cart, also those that came from a list. That is why these counts are higher than in the main funnel.
- The rows must not be added together. With the same lift everywhere the amounts are similar by construction, so they show scale, not a ranking.

**Interpretation.** Most visits end while people are still looking. Many that reach the sign-in page also stop there. The data does not show why.

**Recommendation.** First open the live checkout, fix the tracking and ask visitors why they leave product pages. Look at the sign-in step and the product page before the payment page.

**Confidence: high** that the product page loses the most sessions, **medium** in the exact cart rates, **low** in the money.
Source: [55](../sql/55_funnel_without_scripts.sql), [56](../sql/56_checkout_pages.sql), [58](../sql/58_signin_context.sql), [analysis_funnel.py](../src/analysis_funnel.py).

## 3. New visitors finish far less often than returning visitors

**Fact.** From product view to purchase, new visitors convert at 4.3% (785 of 18,283 sessions) and returning visitors at 13.6% (1,266 of 9,297).
The gap is 9.3 points (8.6 to 10.1, p < 0.001). It exists at every step. From checkout to payment it is 71.4% against 84.0%, a gap of 12.6 points (9.9 to 15.3, p < 0.001).
Returning visitors make 25.5% of sessions but 62.5% of buying sessions.

![Step rates for new and returning visitors](charts/new_and_returning.png)

**Interpretation.** Returning visitors buy more often. This does not show that bringing people back causes purchases: people who want to buy also come back more.

**Money.** Not estimated, because the gap mixes intention with experience.

**Recommendation.** Report every checkout test separately for new and returning visitors, because their starting rates differ so much.

**Confidence: high** in the gap, low in its cause. Source: [55](../sql/55_funnel_without_scripts.sql), [analysis_funnel.py](../src/analysis_funnel.py).

## 4. The buying rate began to fall before Christmas and partly recovered

**Fact.** 1.79% of sessions bought from 26 November to 24 December, and 0.87% from 25 December to 25 January. The change is -0.92 points (-1.02 to -0.83).
-0.71 points come from lower rates within the same kind of visitor and -0.21 points from a different mix of visitors. "Kind" means how often the browser came before and whether it came from an ad click; channel, country and device labels are not used here (finding 5).
The fall began before 24 December: the rate was 1.93% from 26 November to 17 December and 1.22% from 18 to 24 December.
It did not last at full depth. By week, the rate was 2.0% from 7 December, 0.6% from 4 January and 1.4% from 18 January.

![Buying rate by week](charts/buying_rate.png)

**Interpretation.** Demand or intent probably fell; the change in the mix of visitors explains less than a quarter. This fits the end of holiday shopping, but there is no earlier year to confirm it.

**Money.** No opportunity is claimed, because a seasonal fall cannot simply be won back.

**Recommendation.** Do not use December as the baseline for a January to March plan. Plan test length with traffic as after Christmas.

**Confidence: high** in the fall, medium in the reading. Source: [60](../sql/60_daily_funnel.sql), [analysis_funnel.py](../src/analysis_funnel.py).

## 5. Channel, device and country labels cannot guide budget decisions

**Fact.** Among named channels, no conversion rate, revenue per user or average order value differs clearly from organic search. Mobile and desktop do not differ at any step.
1 November to 25 January, main channel rule:

| Channel | Users | Conversion | Revenue per user | Average order | Share of revenue |
|---|---|---|---|---|---|
| Organic search | 94,574 | 1.50% (1.42% to 1.57%) | $1.22 ($1.12 to $1.31) | $66.98 | 34.3% |
| Direct | 59,634 | 1.51% (1.42% to 1.61%) | $1.31 ($1.18 to $1.45) | $70.59 | 23.3% |
| Referral | 23,500 | 1.58% (1.42% to 1.74%) | $1.25 ($1.07 to $1.44) | $69.03 | 8.8% |
| Paid search | 13,268 | 1.46% (1.26% to 1.67%) | $1.25 ($0.97 to $1.60) | $74.39 | 4.9% |
| Unattributable | 60,255 | 1.86% (1.76% to 1.97%) | $1.60 ($1.46 to $1.76) | $70.37 | 28.7% |

![Conversion by channel label](charts/channels.png)

The labels themselves fail simple checks. Real labels should pass all of them. The channel checks use first sessions:

| Check | What real labels would show | What the data shows | Counts | Test |
|---|---|---|---|---|
| Channel and ad click | First sessions with a Google ad click ID are mostly paid search | 5.41% are labelled paid search, against 5.43% without a click ID | 3,057 of 56,520 against 10,986 of 202,340 | p = 0.21, V = 0.005 (all five channels) |
| Country and language | Browsers labelled China use Chinese far more often | 4.0% for China, 3.1% for Germany, 3.7% for the United States | 181 of 4,539, 150 of 4,803 and 4,283 of 116,685 | p = 0.08, V = 0.007 (all countries and languages) |
| Automated traffic and country | One source has one or a few countries | The same country mix as normal visitors | 2,378 against 124,742 first sessions | p = 0.42, V = 0.010 |
| Automated traffic and channel | One source has one channel | The same channel mix | the same sessions | p = 0.79, V = 0.004 |
| Automated traffic and device | One source has one device type | The same device mix | the same sessions | p = 0.73, V = 0.002 |

The last three checks are weaker if the automated traffic came from many sources. The first two do not depend on it.

V is Cramer's V: 0 means unrelated, 1 means that one field fixes the other. With this many rows even a weak link would show.

**What the channel label does carry.** It is not random in every way. It differs by whether the browser was seen before. "Seen before" means no `first_visit` event in the period; for some users the first visit was only not recorded.

| Channel | Users seen before | Conversion, seen before | Conversion, new |
|---|---|---|---|
| Organic search | 3.0% | 6.4% | 1.35% |
| Direct | 4.4% | 6.4% | 1.29% |
| Referral | 5.3% | 7.3% | 1.26% |
| Paid search | 1.3% | 7.9% | 1.38% |
| Unattributable | 8.6% | 7.5% | 1.32% |

The link is clear (chi-square p < 0.001, V = 0.109). Device and country show no such link (p = 0.87 and p = 0.88).
So the higher conversion of the Unattributable group (1.86% against 1.50%) is mostly a difference in visitor mix: among new browsers it is 1.32% against 1.35%.
Device type also fits the operating system: 2 users are labelled mobile with Windows, 30,747 desktop with Windows. So device values may be real as a group, but they still show no link to the automated traffic.

**Interpretation.** Among first sessions, channel values behave as if assigned independently of ad clicks, and country values as if assigned independently of browser language.
All three labels behave as if assigned independently of the automated traffic. Across all users, the channel label is linked to earlier visits, so a raw comparison of channels mixes in returning browsers.
Google says the sample is obfuscated but not how, so the cause is not known. Near-equal results across the named groups say nothing about the real store.

**Recommendation.** Do not move marketing budget or prioritise mobile because of this data.

**Confidence: high** for channel and country, medium for device.
Source: [43](../sql/43_table_users.sql), [52](../sql/52_label_checks.sql), [53](../sql/53_language_and_system.sql), [66](../sql/66_labels_and_first_visit.sql), [analysis_channels.py](../src/analysis_channels.py), [label_checks.py](../src/label_checks.py).

## 6. Few new users come back, and fewer after early December

**Fact.** Over all cohorts, 2.15% of new users came back in the week after their first seven days, and 0.82% in week 4.

| First visit in the week of | New users | Came back in week 1 | Came back in week 4 |
|---|---|---|---|
| 2 November | 16,134 | 2.5% (2.2% to 2.7%) | 1.1% (0.9% to 1.2%) |
| 9 November | 14,225 | 3.6% (3.3% to 4.0%) | 1.4% (1.2% to 1.6%) |
| 16 November | 16,550 | 3.5% (3.2% to 3.7%) | 1.1% (0.9% to 1.2%) |
| 23 November | 18,372 | 2.8% (2.6% to 3.0%) | 0.5% (0.4% to 0.6%) |
| 30 November | 20,798 | 2.9% (2.7% to 3.1%) | 0.6% (0.5% to 0.7%) |
| 7 December | 27,165 | 1.6% (1.5% to 1.8%) | 0.9% (0.8% to 1.0%) |
| 14 December | 24,155 | 1.3% (1.2% to 1.5%) | 0.7% (0.6% to 0.9%) |
| 21 December | 17,013 | 1.4% (1.2% to 1.6%) | 0.5% (0.4% to 0.6%) |
| 28 December | 16,300 | 1.3% (1.1% to 1.5%) | not yet observed |
| 4 January | 22,458 | 1.7% (1.6% to 1.9%) | not yet observed |
| 11 January | 21,008 | 2.0% (1.8% to 2.2%) | not yet observed |

Users of the four weeks from 9 November came back more often in week 1 than users of any week from 7 December on. Only weeks that every user of a cohort could reach are shown, so the cohorts can be compared.

**Interpretation.** People who first came in November may have been shopping for the holidays and looked more than once. The data cannot separate that from a change in the kind of visitor. A browser that deletes its cookies counts as a new user, so the true shares are probably higher.

**Money.** Not estimated. Three months around the holidays are too short for customer lifetime value.

**Recommendation.** Judge a change to the store mainly on what visitors do in their first week, because few come back later. Measure retention again after the tracking is fixed.

**Confidence: high** that few browsers come back, low on the reason. Source: [43](../sql/43_table_users.sql), [analysis_retention.py](../src/analysis_retention.py).

## Other results

- **Missing session source.** The source is missing almost only in very short sessions: 46.9% of sessions with 3 events lack it, but 0.2% of those with more than 50. Buying needs many events, so buyers nearly always have a source. A conversion rate by session source therefore leaves out the short failed visits and must not be used as a ranking. Counting click ID sessions as paid search changes its rate from 0.65% to 0.43% and its size from 7,578 to 61,874 sessions.
- **Ad-click visits are short.** Sessions with a Google click ID buy at 0.36%, the others at 1.62%. But 92.7% of them have ten events or fewer, against 75.5% of the others, and no such short session buys. Among sessions with 31 to 100 events the rates are 17.3% and 14.2%. This says that the visits are short, not that ads work badly.
- **Repeat purchase.** 6.9% of buyers ordered again on another day within 30 days (6.0% to 7.8%, 3,179 buyers with 30 days of follow-up).
- **Time to buy.** Of users who bought within 30 days of their first visit, 67.5% did so within 24 hours and 16.2% after a week or more.
- **Lifetime value.** The data is too short. Three months around the holidays cannot support it.
- **High views, low checkout.** Google Cotopaxi Shell: 1,779 users opened its page and 81 of them took it to checkout (4.6% against 7.4% for apparel, q < 0.001). Google Utility BackPack: 42 of 1,024 (4.1% against 6.1% for bags, q = 0.004). Rates count users who opened the product address, need at least 200 of them, and use shrinkage towards the product group and Benjamini-Hochberg correction.
- **One page with unusual traffic.** 16,939 users opened the Google Dino Game Tee page, but only 1,232 have a recorded view. Almost all landed there and opened nothing else. It is left out of the product comparison, because this looks like one link or campaign and not like a weak product.
- **High checkout, low purchase.** Google Cotopaxi Shell: 50 of 93 users who took it to checkout bought it (53.8% against 69.7% for apparel, q = 0.016). Android Buoy Bottle: 41 of 81 (50.6% against 67.8% for drinkware, q = 0.015).
- **Not judged.** Some products have many views but no checkout at all, for example Google Black Tee. They may be out of stock or have another name at checkout. The product added from a product page is not recorded, so carts cannot be split by product.

Source: [analysis_retention.py](../src/analysis_retention.py), [analysis_items.py](../src/analysis_items.py), [analysis_channels.py](../src/analysis_channels.py), [44](../sql/44_table_session_products.sql).

## Robustness

Thirteen variants: other product page and cart definitions, a cart at any time in the session, one session per user and day, basket page only from 1 November, without 26 to 30 November
(Black Friday to Cyber Monday), without unattributable users, without click ID sessions, without the Dino Game Tee page, and with the automated traffic.
Source: [robustness.py](../src/robustness.py).

| Conclusion | Range over the variants | Survives? |
|---|---|---|
| Most sessions that view a product do not go on to the cart | 14.1% to 31.2% reach it | Yes |
| The cart loses more than checkout or payment | Cart to checkout 36.0% to 53.6% after a product view, 29.1% for all sessions with a cart | Yes, but the exact rate depends on the definition |
| Returning visitors convert better | Gap of 5.4 to 10.8 points from product view to purchase | Yes |
| The buying rate was lower after 24 December than before | -1.05 to -0.76 points | Yes |
| Many customers stop at payment information | 62.0% continue with the automated traffic, 76.2% to 83.3% without | **No**, it came from that traffic |
| Unattributable users convert best | 1.86% under the main rule, 0.83% under the alternative rule | **No**, it depends on the rule and on the share of returning browsers |
| Referral converts better than organic search | Only under the alternative rule | **No** |

The alternative rule favours users with many events, because they have more chances to show a known channel. Buyers have many events.

## A/B test candidates

Three pages were compared: the sign-in page, the name and address form and the product page.
A test is the second step, after a check of the live site and the tracking. The pages are compared per user, with test length and choice, in [ab_test_plan.md](ab_test_plan.md).

## Limits

- Obfuscation: channel, country and device labels fail simple checks (finding 5), revenue is rounded, and hours of the day are flat, so nothing is said about time of day.
- A basket page view can be an empty basket, and a product added on its own page is missed if the basket is never opened (main funnel).
- Other automated traffic may remain. Two unusual traffic patterns were found: the cap page (finding 1) and the landings on the Dino Game Tee page. Only the first is removed.
- This is observational data. It shows where to test, not what works.
