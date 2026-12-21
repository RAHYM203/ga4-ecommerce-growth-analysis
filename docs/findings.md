# Findings

Data: Google's obfuscated GA4 sample from the Google Merchandise Store. The figures describe the sample, not the true performance of the store. "User" means a browser or device, not a person.
Unless stated otherwise, the window is 26 November 2020 to 25 January 2021 (61 days) and scripted traffic is left out (finding 1).
Intervals are 95% and come from 2,000 bootstrap samples of users with a fixed seed. Comparisons are Holm-corrected.
Money is for the observed window only and is never annualised. Definitions are in [metrics.md](metrics.md).

## Main funnel

Sessions that did each step in time order. Tied events count as in order.

| Step | Sessions | Share of previous step | 95% interval |
|---|---|---|---|
| All sessions | 247,496 | | |
| Opened a product page | 27,580 | 11.1% | 11.0% to 11.3% |
| Reached the cart | 7,231 | 26.2% | 25.6% to 26.8% |
| Began checkout | 3,442 | 47.6% | 46.4% to 48.8% |
| Entered payment | 2,697 | 78.4% | 77.0% to 79.7% |
| Bought | 2,051 | 76.0% | 74.5% to 77.8% |

![Visits that reached each step](charts/funnel.png)

From product page to purchase: 7.4% (7.1% to 7.8%). The store had 3,359 buying sessions in total. The others added products
straight from a list or did not follow this order.

At user level, steps may be spread over several sessions: 23,068 users opened a product page and 2,218 of them completed the path (9.6%).
This is higher than the session rate because some people return to finish.

Source: [55](../sql/55_funnel_without_scripts.sql), [analysis_funnel.py](../src/analysis_funnel.py).

## 1. Automated traffic made payment look like the big problem

**Fact.** From 1 November to 15 December, about 53 first sessions a day opened the page of the same cap, against about 4 a day afterwards.
Many followed identical paths of more than 80 steps. These 2,378 users made 27.4% of all checkout sessions up to 15 December but only 21 orders ($2,126).
With them, 62.0% of main-funnel checkouts reach payment. Without them, 78.4% do.

**Interpretation.** This looks like automated traffic, such as a test robot. Most of the apparent payment leak comes from this traffic.

![Step rates with and without the automated traffic](charts/automated_traffic.png)

**Recommendation.** Filter this traffic before measuring checkout. Do not start a payment redesign because of the raw funnel.

**What the rule changes:**

| Measure | All traffic | Without the automated traffic |
|---|---|---|
| Sessions | 248,669 | 247,496 |
| Opened a product page | 28,683 | 27,580 |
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

**Confidence: high** that the pattern is not normal shopping; medium on what it is.
Source: [54](../sql/54_scripted_sessions.sql), [60](../sql/60_daily_funnel.sql), [61](../sql/61_rule_cost.sql), [rule_effect.py](../src/rule_effect.py).

## 2. Most visits end before checkout

**Fact.** 73.8% of product page sessions never reach the cart, and 52.4% of cart sessions never begin checkout. After that, about three in four continue at each step.
Of the 6,712 sessions that went from the basket to the sign-in page, 36.5% did not reach the information form: 43.4% for new visitors and 29.7% for returning visitors.
That count includes people who opened the sign-in page later, for example from the menu. In 5,877 sessions the first view of this page came straight from the basket; 32.2% of these did not reach the form.
Another 1,697 sessions reached the form without opening the sign-in page first.

**Money.** Extra revenue in the 61 days if one step rate improved:

| Leak | Low | Base | High | Sampling interval of base |
|---|---|---|---|---|
| Product page to cart | $727 | $3,633 | $10,900 | $3,407 to $3,858 |
| Cart to checkout | $1,143 | $5,713 | $17,140 | $5,393 to $6,047 |
| Checkout to payment | $1,137 | $5,687 | $17,061 | $5,366 to $6,001 |
| Payment to purchase | $953 | $4,767 | $14,301 | $4,483 to $5,066 |

*Formula:* sessions at the step x step rate x lift x later rate x (1 - share who buy anyway) x quality x revenue per buying session ($72.98).

- *Lift:* the step rate rises by 2%, 5% or 10% of itself. This is an assumption, not a measurement. For comparison, the step rates moved more than 5% between most weeks.
- *Buy anyway:* measured. Between 2.9% and 22.2% of leavers ordered later in the window, and they are taken out.
- *Quality:* recovered visitors are assumed to finish at 25%, 50% or 75% of the usual later rate, because they were less determined than existing buyers.
- The steps after the cart use every session that reached the cart, also those that came from a list.
- The rows must not be added together. With the same lift everywhere the amounts are similar by construction, so they show scale, not a ranking.

**Interpretation.** Most visits end while people are still looking. Many that reach the sign-in page also stop there. The data does not show why.

**Recommendation.** Test the sign-in step and the product page before the payment page.

**Confidence: high** in the order of the losses, **low** in the money.
Source: [55](../sql/55_funnel_without_scripts.sql), [56](../sql/56_checkout_pages.sql), [58](../sql/58_signin_context.sql), [analysis_funnel.py](../src/analysis_funnel.py).

## 3. New visitors finish far less often than returning visitors

**Fact.** From product page to purchase, new visitors convert at 4.3% (785 of 18,283 sessions) and returning visitors at 13.6% (1,266 of 9,297).
The gap is 9.3 points (8.6 to 10.1, p < 0.001). It exists at every step. From checkout to payment it is 71.4% against 84.0%, a gap of 12.6 points (9.9 to 15.3, p < 0.001).
Returning visitors make 25.5% of sessions but 62.5% of buying sessions.

![Step rates for new and returning visitors](charts/new_and_returning.png)

**Interpretation.** Being a returning visitor is associated with buying. This does not show that bringing people back causes purchases: people who want to buy also come back more.

**Money.** Not estimated, because the gap mixes intention with experience.

**Recommendation.** Report every checkout test separately for new and returning visitors, because their starting rates differ so much.

**Confidence: high** in the gap, low in its cause. Source: [55](../sql/55_funnel_without_scripts.sql), [analysis_funnel.py](../src/analysis_funnel.py).

## 4. The buying rate halved after 24 December and partly recovered

**Fact.** 1.79% of sessions bought from 26 November to 24 December, and 0.87% from 25 December to 25 January. The change is -0.92 points (-1.02 to -0.83).
-0.77 points come from lower rates within the same kind of visitor and -0.15 points from a different mix of visitors.
The fall did not last at full depth. By week, the rate was 2.0% from 7 December, 0.6% from 4 January and 1.4% from 18 January.

![Buying rate by week](charts/buying_rate.png)

**Interpretation.** Demand or intent probably fell; the change in new and returning visitors explains little. This fits the end of holiday shopping, but there is no earlier year to confirm it.

**Money.** No opportunity is claimed, because a seasonal fall cannot simply be won back.

**Recommendation.** Do not use December as the baseline for a January to March plan. Plan test length with traffic as after Christmas.

**Confidence: high** in the fall, medium in the reading. Source: [60](../sql/60_daily_funnel.sql), [analysis_funnel.py](../src/analysis_funnel.py).

## 5. Channel, device and country cannot guide budget decisions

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

The labels themselves fail simple checks. Real labels should pass all of them:

| Check | What real labels would show | What the data shows | Counts | Test |
|---|---|---|---|---|
| Channel and ad click | First sessions with a Google ad click ID are mostly paid search | 5.41% are labelled paid search, against 5.43% without a click ID | 3,057 of 56,520 against 10,986 of 202,340 | p = 0.21, V = 0.005 |
| Country and language | Browsers labelled China use Chinese far more often | 4.0% for China, 3.1% for Germany, 3.7% for the United States | 181 of 4,539, 150 of 4,803 and 4,283 of 116,685 | p = 0.08, V = 0.007 |
| Automated traffic and country | One robot has one or a few countries | The same country mix as normal visitors | 2,378 against 124,742 first sessions | p = 0.42, V = 0.010 |
| Automated traffic and channel | One robot has one channel | The same channel mix | the same sessions | p = 0.79, V = 0.004 |
| Automated traffic and device | One robot has one device type | The same device mix | the same sessions | p = 0.73, V = 0.002 |

V is Cramer's V: 0 means unrelated, 1 means that one field fixes the other. With this many rows even a weak link would show.

**Interpretation.** Channel values behave as if assigned independently of ad clicks, and country values as if assigned independently of browser language.
All three labels behave as if assigned independently of the automated traffic. Google says the sample is obfuscated but not how, so the cause is not known.
If labels are independent of behaviour, equal results across groups are expected and say nothing about the real store.

**Recommendation.** Do not move marketing budget or prioritise mobile because of this data.

**Confidence: high** for channel and country, medium for device.
Source: [43](../sql/43_table_users.sql), [52](../sql/52_label_checks.sql), [53](../sql/53_language_and_system.sql), [analysis_channels.py](../src/analysis_channels.py), [label_checks.py](../src/label_checks.py).

## Other results

- **Missing session source.** The source is missing almost only in very short sessions: 46.9% of sessions with 3 events lack it, but 0.2% of those with more than 50. Buying needs many events, so buyers nearly always have a source. A conversion rate by session source therefore leaves out the short failed visits and must not be used as a ranking. Counting click ID sessions as paid search changes its rate from 0.65% to 0.43% and its size from 7,578 to 61,874 sessions.
- **Retention.** 2.15% of new users came back in the week after their first seven days, and 0.82% in week 4. Only fully observed weeks are compared.
- **Repeat purchase.** 6.9% of buyers ordered again on another day within 30 days (6.0% to 7.8%, 3,179 buyers with 30 days of follow-up).
- **Time to buy.** Of users who bought within 30 days of their first visit, 67.5% did so within 24 hours and 16.2% after a week or more.
- **Lifetime value.** The data is too short. Three months around the holidays cannot support it.
- **High views, low checkout.** Google Dino Game Tee: 1,232 users opened its page and 11 of them took it to checkout (0.9% against 6.6% for apparel, q < 0.001). Google Utility BackPack: 42 of 1,011 (4.2% against 6.1% for bags, q = 0.004). Both rates use at least 200 viewing users, shrinkage towards the product group and Benjamini-Hochberg correction.
- **High checkout, low purchase.** Google Cotopaxi Shell: 50 of 93 users who took it to checkout bought it (53.8% against 69.7% for apparel, q = 0.016). Android Buoy Bottle: 41 of 81 (50.6% against 67.8% for drinkware, q = 0.015).
- **Not judged.** Some products have many views but no checkout at all, for example Google Black Tee. They may be out of stock or have another name at checkout. The product added from a product page is not recorded, so carts cannot be split by product.

Source: [analysis_retention.py](../src/analysis_retention.py), [analysis_items.py](../src/analysis_items.py), [analysis_channels.py](../src/analysis_channels.py), [44](../sql/44_table_session_products.sql).

## Robustness

Ten variants: other product page and cart definitions, one session per user and day, basket page only from 1 November, without 26 to 30 November
(Black Friday to Cyber Monday), without unattributable users, without click ID sessions, and with scripted users.
Source: [robustness.py](../src/robustness.py).

| Conclusion | Range over the variants | Survives? |
|---|---|---|
| Most product page sessions never reach the cart | 14.1% to 28.7% reach it | Yes |
| The cart loses more than checkout or payment | Cart to checkout 36.0% to 53.6% | Yes, but the exact rate depends on the definition |
| Returning visitors convert better | Gap of 5.4 to 10.8 points from product page to purchase | Yes |
| The buying rate fell after 24 December | -1.05 to -0.76 points | Yes |
| Many customers stop at payment information | 62.0% continue with scripted users, 76.2% to 83.3% without | **No**, it came from the script |
| Unattributable users convert best | 1.86% under the main rule, 0.83% under the alternative rule | **No**, it depends on the rule |
| Referral converts better than organic search | Only under the alternative rule | **No** |

The alternative rule favours users with many events, because they have more chances to show a known channel. Buyers have many events.

## A/B test candidates

Three pages are worth testing: the sign-in page, the information form and the product page.
They are compared per user, with test length and choice, in [ab_test_plan.md](ab_test_plan.md).

## Limits

- Obfuscation: channel, country and device values behave as if assigned independently of behaviour, revenue is rounded, and hours of the day are flat, so nothing is said about time of day.
- A basket page view can be an empty basket.
- Other scripts may remain. Only one clear pattern was found.
- This is observational data. It shows where to test, not what works.
