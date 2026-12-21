# A/B test plan for next quarter

Data: Google's obfuscated GA4 sample from the Google Merchandise Store, without the automated traffic (finding 1 in [findings.md](findings.md)).
A user is a browser or device, not a person. Money is for the observed days only.

## Choice in short

**Test the sign-in page: let people continue to checkout without an account.**

| | |
|---|---|
| Who | Users who open the sign-in page straight from the basket |
| Primary metric | Share of these users who open the information form within 7 days |
| Baseline | 59.8% (cautious), 67.3% (optimistic) |
| Smallest effect planned for | +4.2 points, a 7% relative lift |
| Sample | 2,105 users per group |
| Length with cautious traffic | 12 full weeks, plus 1 week of follow-up |
| Length with optimistic traffic | 7 full weeks for the same sample, plus 1 week of follow-up |

The gain is small in money. A successful test is worth about $206 a week with traffic as after Christmas and $611 with the average of the full period. Choose a version that is cheap to build.

## Three candidates

All figures are per user, 26 November to 18 January (54 days). Success and purchases count for 7 days after the first visit to the page.

| | Sign-in page | Information form | Product page |
|---|---|---|---|
| Eligible users | 4,808 | 4,530 | 19,181 |
| Success means | Opens the information form | Opens the payment page | Adds to cart or opens the basket |
| Success rate | 67.3% | 76.4% | 29.4% |
| Users who leave | 1,572 | 1,070 | 13,546 |
| Users who buy | 37.5% | 59.5% | 9.4% |
| Extra revenue if the success rate rises by 5% of itself | $3,365 | $5,159 | $3,631 |
| Leavers who must stay for that | 10.3% | 16.2% | 2.1% |
| Extra revenue if 1 in 10 leavers stay | $3,269 | $3,191 | $17,456 |
| Weeks to detect a 5% lift, cautious traffic | 23 | 16 | 22 |
| Confidence that a change can help (judgement) | Medium | Low to medium | Low |
| Effort (judgement) | Medium, high if guest checkout does not exist | Low to medium | Medium, tracking must be fixed first |
| **Rank** | **1** | **2** | **3** |

Extra revenue assumes that people who are won back finish half as often as others, as in the base case of the findings.

**Why the sign-in page.**

1. *Room.* It loses 1,572 users who had asked to check out, 47% more than the form. In sessions, 36.5% of those who saw both basket and sign-in page never reach the form.
2. *A visible reason.* In 5,877 sessions people came straight from the basket, and 1,894 of these never reached the form. Of the 1,894, 524 ended the visit on the sign-in page, 353 went back to the basket and 334 went to the home page.
   This shows people turning away at this page. For the form we see only that they stop.
3. *Size of the possible change.* A sign-in demand can be removed. An address form can only be made shorter, because the store needs an address.
4. *Order.* The page comes first. Whoever leaves here never sees the form.

**What speaks against it.** With the same relative lift the form brings more money ($5,159 against $3,365) and needs less time. We still prefer the sign-in page because the form would have to keep 16.2% of its leavers for that, against 10.3% here.
If 1 in 10 leavers stay, both are worth the same. This is a close call, not a proof.

**Why not the product page.** 1 in 10 leavers sounds small, but it would be a 24% lift of the success rate. Most of these visitors only look: 9.4% buy within 7 days. `add_to_cart` is also not recorded on product pages.

**What this data cannot show**

- Whether guest checkout already exists. 1,697 sessions reached the form without opening the sign-in page first. They may have been signed in already, or used another way.
- Why people leave: no error messages, no failed sign-ins, no form fields.
- What the `registersuccess` page means. It follows the sign-in page in 1,972 of the 5,877 sessions. It may be a new account or a normal sign-in.

**First step, before building anything:** open the real checkout and look. If guest checkout already exists, the test becomes "guest checkout as the main button". If it does not, estimate the cost of building it first.

## Hypothesis

If people can continue without an account, more of those who start checkout will reach the information form, because the page no longer asks for something they did not come for.

- **Control:** the sign-in page as it is today.
- **Variant:** the same page with "Continue without an account" as the first and largest button. Signing in stays possible below it. An account is offered after the order.
- **Nothing else changes:** same basket, form, prices and shipping.

## Unit and metrics

**Randomisation:** by browser (`user_pseudo_id`), 50 to 50, at the first time the sign-in page is opened from the basket. The browser always sees the same version. One person with two devices can see both, which makes a real effect look smaller.

**Primary metric:** share of eligible users who open the information form within 7 days (168 hours) of that first view. Each user counts once. 98.3% to 98.9% of successes come within one day, so 7 days lose almost nothing.

**This metric does not prove more revenue.** The variant removes a barrier just before the form, so some rise is almost automatic. People who are less sure may leave one step later. What follows:

- A positive result allows a rollout only if the guardrails hold.
- It is reported as "more people reach the form", never as "more revenue".
- The payment page rate is the second number to look at. If the form rate rises and the payment rate does not, the loss has only moved.

**Guardrails,** all per eligible user within 7 days:

| Guardrail | Baseline, cautious to optimistic | Stop or hold if |
|---|---|---|
| Purchase rate | 29.7% to 37.5% | See decision rule |
| Revenue per user | $16.08 to $27.99 | 95% interval entirely below 0 |
| Payment page rate | 41.5% to 49.5% | 95% interval entirely below 0 |
| Users with an error at sign-in or on the form | Not recorded today | Clearly more in the variant. Severe errors stop the test at once |

New accounts will probably fall. This is expected and is reported next to the result.

## Sample size

Two groups of equal size, two-sided 5% level, 80% power. Traffic is eligible users per week, without the automated traffic.

| Case | Period | Users per week | Baseline | Per group for a 7% lift | Weeks |
|---|---|---|---|---|---|
| Cautious | 25 December to 18 January | 367 | 59.8% | 2,105 | 12 |
| Optimistic | 26 November to 18 January | 623 | 67.3% | 1,491 | 5 |

The cautious case ends before buying picked up again in the week of 18 January (finding 4), so next quarter may well be better than this.

We plan with the larger sample of 2,105 per group. With optimistic traffic it is reached in 7 weeks.

*Formula:* n = (1.96 + 0.84)² x (p1(1 - p1) + p2(1 - p2)) / (p2 - p1)².

*Simulation, 200,000 tests for each line:* with a true lift of 7%, the test finds it in 80.1% (cautious) and 79.9% (optimistic) of the runs. Without an effect it gives a false alarm in 5.0% of the runs in both cases.

### Smallest detectable effect by test length

Rise in percentage points, with the relative lift in brackets.

| Weeks | Users per group, cautious | Form rate, cautious | Purchase rate, cautious | Users per group, optimistic | Form rate, optimistic | Purchase rate, optimistic |
|---|---|---|---|---|---|---|
| 2 | 366 | 9.8 (16.4%) | 9.8 (33.0%) | 623 | 7.2 (10.7%) | 7.8 (20.8%) |
| 4 | 733 | 7.0 (11.7%) | 6.9 (23.1%) | 1,246 | 5.1 (7.6%) | 5.5 (14.6%) |
| 6 | 1,100 | 5.8 (9.6%) | 5.6 (18.8%) | 1,869 | 4.2 (6.3%) | 4.5 (11.9%) |
| 8 | 1,467 | 5.0 (8.4%) | 4.8 (16.2%) | 2,493 | 3.7 (5.4%) | 3.9 (10.3%) |
| 12 | 2,200 | 4.1 (6.8%) | 3.9 (13.2%) | 3,739 | 3.0 (4.5%) | 3.2 (8.4%) |
| 16 | 2,934 | 3.6 (5.9%) | 3.4 (11.4%) | 4,986 | 2.6 (3.9%) | 2.7 (7.3%) |
| 24 | 4,401 | 2.9 (4.9%) | 2.8 (9.3%) | 7,479 | 2.1 (3.2%) | 2.2 (5.9%) |

Weekly traffic falls a little in long tests, because returning browsers enter only once. The long rows are therefore slightly too hopeful.

![Smallest detectable rise by test length](charts/detectable_effect.png)

### Does this fit the improvement assumed in the revenue scenarios?

The scenarios in the findings raise the whole step from cart to checkout, not only this page. If the sign-in page had to deliver all of it:

| Scenario | Extra checkouts in 61 days | Rise needed on this page | Can 12 cautious weeks detect it? |
|---|---|---|---|
| Low, 2% | 120 | 2.0 points | No |
| Base, 5% | 299 | 5.1 points | Yes, the limit is 4.1 points |
| High, 10% | 598 | 10.2 points | Yes |

**Plainly:**

- If the page itself improves by only 5%, cautious traffic needs 23 weeks. One quarter is not enough.
- That is why the plan is for 7%, and why the variant is a real change and not new wording. A 7% lift means keeping 10.4% of the leavers (cautious).
- The test cannot prove more purchases. The expected rise is about 1.0 points, and proving it would take 30,639 users per group. That is why the primary metric is an earlier step.
- If the first look at the site shows that only a small change is possible, do not run this test. Test the information form instead.

## Running the test

- **Full weeks only.** Start on a Monday and end on a Sunday. Close entry at the end of the first full week in which both groups have 2,105 users, but after 12 weeks at the latest. Then wait 7 days so that the last users have their full window.
- **No early stopping.** Nobody looks at the metrics by group before the end, except for errors and group sizes. In the simulation, stopping at the first significant result of 12 weekly looks raises false alarms from 5% to 21%.
- **Group size check (sample ratio mismatch).** Chi-square test against 50 to 50 every week. If p < 0.001, stop and find the fault; do not read the result. With 4,210 users this means a smaller group of 1,998 or less.
- **Analysis.** Compare all assigned users, difference in shares with a 95% interval. New and returning visitors are reported separately for information only, not as new tests.
- **Automated traffic.** Leave it out with a rule fixed before the start that uses only behaviour before the sign-in page.

## Decision rule

| Result on the form rate | Guardrails | Decision |
|---|---|---|
| **Positive:** 95% interval above 0 | None is entirely below 0, and the purchase interval stays above -3 points | Roll out. Follow purchases for one more quarter |
| **Positive, but conflict:** a guardrail interval is entirely below 0 | | Do not roll out. More people reach the form but the store loses. Find where they stop |
| **Positive, but unclear:** the purchase interval goes below -3 points | | Hold. Do not call it a win. Decide by cost, or repeat with more traffic |
| **Inconclusive:** interval includes 0 | Any | Keep the control. Do not extend the test. Effects above about 4 points are unlikely, so test the information form next |
| **Negative:** interval below 0 | Any | Keep the control and write down what was learned |

The purchase rate can be measured only to about ±2.7 points with the cautious sample. The guardrail therefore catches large damage, not small damage. The limit of -3 points is a business judgement and must be agreed before the start.

## Tracking to fix first

1. An event when a user is assigned, with the version, sent once at the sign-in page.
2. Separate events for sign-in, new account, guest checkout and failed sign-in.
3. An error event with a reason, on the sign-in page and the form.
4. `purchase` always with order number and revenue. 450 purchases in this data have neither.
5. `add_to_cart` on product pages. It is not needed for this test, but it is for the next one.
6. A filter for automated traffic.

Before the start, run both groups with the same page for one week. Group sizes and rates must agree.

## Sources

[59](../sql/59_test_candidates.sql) users, successes and purchases per candidate; [58](../sql/58_signin_context.sql) pages before and after sign-in;
[56](../sql/56_checkout_pages.sql) checkout pages; [test_plan.py](../src/test_plan.py) sample sizes, detectable effects and simulation. Results are in `results/test_*.csv`.
