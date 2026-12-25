# Plan for next quarter: check first, then maybe test

Data: Google's obfuscated GA4 sample from the Google Merchandise Store, without the traffic that looks automated (finding 1 in [findings.md](findings.md)).
A user is a browser or device, not a person. Money is for the observed days only. The figures describe the sample, not the true performance of the store.
The plan starts where the data ends, on 31 January 2021. "Next quarter" is the quarter after that.

## Recommendation in short

**Step 1, next quarter: open the live checkout, fix the tracking and find out why people leave product pages.**

**Step 2, only under conditions: test checkout without an account.** Run it only if

- the live store does not offer it yet,
- building it costs less than the limit below, and
- the business has set a weekly loss that it can accept, and the test is large enough to see it.

If guest checkout already exists, do not run this test. The next candidate is then a shorter name and address form.

**Why not test at once?**

- There are signs that guest checkout already exists ([below](#what-this-data-cannot-show)).
- The click on the checkout button is not recorded, so the data cannot tell who really tried to check out.
- The test can miss a fall in purchases that costs almost $695 a week, more than three times the $206 it hopes to gain. With the optimistic traffic it is $1,627 against $611.
- It does not fit in the quarter: the test alone takes 14 weeks.

## Calendar

| When | What | Done when |
|---|---|---|
| Next quarter, week 1 | Open the live checkout without an account | We know if guest checkout exists |
| Weeks 1 to 2 | Business sets the acceptable weekly loss and the cost limit | Two numbers are written down |
| Weeks 1 to 6 | Fix the tracking ([list](#tracking-to-fix-first)) | Events arrive for every step |
| Weeks 2 to 6 | User research on product pages ([below](#user-research-for-the-largest-loss)) | One clear idea to test, or none |
| Weeks 7 to 10 | Measure a new baseline from the checkout click | Baseline and traffic are known, and the test size is calculated again |
| Weeks 8 to 11 | Build the variant, if the conditions hold | It works on desktop and phone |
| Week 12 | Same-page test: both groups see the old page | Group sizes and rates agree |
| Week 13 | Decide: run, change or stop | |
| Quarter after next, weeks 1 to 12 | The test | 2,105 users per group, or the size for the chosen limit |
| Week 13 | Wait for late purchases, then decide | |

Same-page test, test and waiting take 1 + 12 + 1 = 14 weeks. A quarter has 13. The set-up comes before that. The weeks for set-up are estimates, not results from the data.
Next quarter can finish everything up to the decision in week 13. If the conditions fail, the tracking and the research are still useful.

## User research for the largest loss

The largest loss is between product page and cart. The project can measure it only in part: a product added on its own page leaves no event, so it is seen only if the visitor then opens the basket page ([findings.md](findings.md), main funnel). What is also missing is a reason why people leave, so there is no idea to test yet.

1. **Watch 5 to 8 people** look for a gift on the live store, on a phone and on a computer. Note where they hesitate.
2. **Ask one question** on product pages for two weeks: "What stopped you from adding this product?"
3. **Write one hypothesis.** Test it only if several people named the same problem.

The possible gain is larger here: if 1 in 10 leavers stay, $17,456 in 54 days, against $3,269 at the sign-in page. But that would be a 24% lift of the success rate, and nothing in the data says that it is possible.

## Is the test worth it?

| | |
|---|---|
| Change | Continue to checkout without an account |
| Who | Users who open the sign-in page straight from the basket. Better: users who click the checkout button, once this is recorded |
| Primary metric | Share of these users who open the name and address form within 7 days |
| Baseline | 59.8% (cautious), 67.3% (optimistic) |
| Smallest effect planned for | +4.2 points, a 7% relative lift |
| Sample | 2,105 users per group |
| Length with cautious traffic | 12 full weeks, plus 1 week of same-page test and 1 week of follow-up |
| Length with optimistic traffic | 7 full weeks for the same sample, plus the same 2 weeks |

A successful test is worth about $206 a week with traffic as after Christmas and $611 with the average of 26 November to 18 January, once everyone gets the change.

**Cost limit: at most $1,659 times the profit margin.** This is for traffic as after Christmas and a payback within three months. Above it, the test then loses money on average, even if the 7% lift is real. With the average traffic before 19 January the limit would be $5,534.

- After a success, 20% of users stay on the old page for another quarter (see the decision rule). The other 80% bring $2,148 in three months (13 weeks) with cautious traffic, and $6,351 with optimistic traffic. With all users it would be $2,684 to $7,938.
- This is sales, not profit, and the data has no margins.
- The cost is paid before the test, the gain comes only after a success. Even if the 7% lift is real, the test leads to a rollout in 77% of cases (cautious). The expected value is therefore about $1,659 of sales, and the limit is this amount times the margin.
- The limit takes the 7% as certain. If you give it only a 50% chance, halve the limit.
- Correction: until 25 December 2026 this plan used $2,148 as the limit. That is the gain after a success and leaves out the tests that fail.
- The limit counts three months because the data covers one season and cannot show how long a gain lasts. A business that accepts a longer payback can set a higher limit.

7% is not a forecast. It is the smallest lift that 12 cautious weeks can reliably show. Smaller lifts bring less, here with all users on the new page:

| True lift | A week, cautious | Three months, cautious | A week, optimistic |
|---|---|---|---|
| 2% | $59 | $767 | $174 |
| 5% | $147 | $1,917 | $436 |
| 7% | $206 ($173 to $240) | $2,684 | $611 ($563 to $658) |

The 95% intervals cover only the sampling error of the observed revenue. They do not cover the assumptions. The optimistic figures are three times the cautious ones because before Christmas more people came to the page, more of them bought, and they spent more.

## Three candidates

"Product page" counts recorded product views only. All figures are per user, 26 November to 18 January (54 days). Success and purchases count for 7 days after the first visit to the page.

| | Sign-in page | Name and address form | Product page |
|---|---|---|---|
| Eligible users | 4,808 | 4,530 | 19,181 |
| Success means | Opens the name and address form | Opens the payment page | Adds to cart or opens the basket |
| Success rate | 67.3% | 76.4% | 29.4% |
| Users who leave | 1,572 | 1,070 | 13,546 |
| Users who buy | 37.5% | 59.5% | 9.4% |
| Extra revenue if the success rate rises by 5% of itself | $3,365 | $5,159 | $3,631 |
| Leavers who must stay for that | 10.3% | 16.2% | 2.1% |
| Extra revenue if 1 in 10 leavers stay | $3,269 | $3,191 | $17,456 |
| Weeks to detect a 5% lift, cautious traffic | 23 | 16 | 22 |
| Confidence that a change can help (judgement) | Medium, if guest checkout is missing | Low to medium | Low, no idea yet |
| Effort (judgement) | Medium, high if guest checkout does not exist | Low to medium | Medium, tracking must be fixed first |

Extra revenue assumes that people who are won back finish half as often as others, as in the base case of the findings.

**Sign-in page or name and address form?** The answer depends on what a change can do. Cautious traffic, gains with all users on the new page:

| Assumption | | Sign-in page | Name and address form |
|---|---|---|---|
| Both rise by 7% | Gain a week | $206 | $365 |
| | Leavers who must stay | 10.4% | 17.4% |
| | Weeks to detect it | 12 | 8 |
| 1 in 10 leavers stay on both | Gain a week | $198 | $210 |
| | Lift this needs | 6.7% | 4.0% |
| | Weeks to detect it | 13 | 25 |
| Safety limit of 3.5 points | Weeks | 12 | 17 |

- *For the form:* people there are closest to buying (59.5% buy within 7 days, against 37.5% at the sign-in page). At the same lift it brings more money, and the main measure shows it sooner. It needs no check of what the store already offers.
- *For the sign-in page:* the step can be removed. An address form can only be shortened, because the store needs an address. If both keep the same share of leavers, the money is about equal and the sign-in test needs half the time. With the same safety limit it is also shorter, 12 weeks against 17, because the purchase rate at the form is harder to check. More users stop here: 1,572, which is 47% more than at the form.
- *Choice:* the sign-in page, only if guest checkout is missing. If it exists, the form. "Closer to buying" is not a reason for either: whoever is further along is always closer.

**What happens at the sign-in page.** In 5,877 sessions people came straight from the basket, and 1,894 of these did not reach the form. Of the 1,894, 524 ended the visit on the sign-in page, 353 went back to the basket and 334 went to the home page. Another 296 saw the `registersuccess` page and still did not reach the form. If that page means a finished sign-in, this change would not help them.

**Why not the product page.** 1 in 10 leavers sounds small, but it would be a 24% lift of the success rate. The data does not show why these visitors leave, so there is no change to test yet.

### What this data cannot show

- Whether guest checkout already exists. There are signs that it does:
  - 567 of the 2,980 first-ever sessions that came to the sign-in page from the basket went straight on to the form. Only 2 of the 567 saw a `registersuccess` page, and 323 bought. A first-ever session has no earlier sign-in in this browser. But it can belong to a person who already had an account.
  - 1,697 sessions reached the form without opening the sign-in page first.
  - 5 sessions opened an address that starts with `guestregister.html`, a name that fits a guest step. All of them saw an error page, so this is only a hint ([independent_recount.py](../src/independent_recount.py)).
- Why people leave: no error messages, no failed sign-ins, no form fields.
- Who really tried to check out. The data shows only that the basket was the page before. The click on the checkout button is not recorded, and every page has a way to sign in.
  2.2% of home page views and 0.7% of other page views lead straight to the sign-in page. At these rates, 220 to 653 of the 5,877 basket cases (4% to 11%) are ordinary sign-ins. Most of those never reach the form, so they would be 9% to 30% of the 1,894 lost sessions.
  Without them, 69.7% to 74.7% of sessions reach the form instead of 67.8%, and there is less to win. This is an estimate, not a measurement.
- What the `registersuccess` page means. It follows the sign-in page in 1,972 of the 5,877 sessions. It may be a new account or a normal sign-in.

## Hypothesis of the test

If people can continue without an account, more of those who start checkout will reach the name and address form, because one step before the form is no longer required.

- **Control:** the sign-in page as it is today.
- **Variant:** the same page with "Continue without an account" as the first and largest button. Signing in stays possible below it. An account is offered after the order.
- **Nothing else changes:** same basket, form, prices and shipping.

## Unit and metrics

**Randomisation:** by browser (`user_pseudo_id`), 50 to 50, at the first time the sign-in page is opened from the basket. The browser always sees the same version. One person with two devices can see both, which makes a real effect look smaller.

**Primary metric:** share of eligible users who open the name and address form within 7 days (168 hours) of that first view. Each user counts once. 98.3% to 98.9% of successes come within one day, so 7 days lose almost nothing.

**This metric does not prove more revenue.** The variant removes a barrier just before the form, so some rise is almost automatic. People who are less sure may leave one step later. What follows:

- A positive result allows a rollout only if the guardrails hold.
- It is reported as "more people reach the form", never as "more revenue".
- The payment page rate is the second number to look at. If the form rate rises and the payment rate does not, the loss has only moved.

**Guardrails,** all per eligible user within 7 days:

| Guardrail | Baseline, cautious to optimistic | Stop or hold if |
|---|---|---|
| Purchase rate | 29.7% to 37.5% | One-sided 95% bound at or below -3.5 points |
| Revenue per user | $16.08 to $27.99 | 95% interval entirely below 0 |
| Payment page rate | 41.5% to 49.5% | 95% interval entirely below 0 |
| Users with an error at sign-in or on the form | Not recorded today | Clearly more in the variant. Severe errors stop the test at once |

New accounts will probably fall. This is expected and is reported next to the result.

## Sample size

Two groups of equal size, two-sided 5% level, 80% power. Traffic is eligible users per week, without the traffic that looks automated.

| Case | Period | Users per week | Baseline | Per group for a 7% lift | Weeks |
|---|---|---|---|---|---|
| Cautious | 25 December to 18 January | 367 | 59.8% | 2,105 | 12 |
| Optimistic | 26 November to 18 January | 623 | 67.3% | 1,491 | 5 |

The cautious case ends before buying picked up again in the week of 18 January (finding 4), so next quarter may well be better than this.

The plan uses the larger sample of 2,105 per group. With optimistic traffic it is reached in 7 weeks.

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

**What this means for the test:**

- If the page itself improves by only 5%, cautious traffic needs 23 weeks. One quarter is not enough.
- That is why the plan is for 7%, and why the variant removes a step. A 7% lift means keeping 10.4% of the leavers (cautious).
- The test cannot prove more purchases. The expected rise is about 1.0 points, and proving it would take 30,639 users per group. That is why the primary metric is an earlier step.
- If the first look at the site shows that only a small change is possible, do not run this test. Test the name and address form instead.

## Running the test

- **Full weeks only.** Start on a Monday and end on a Sunday. Close entry at the end of the first full week in which both groups have 2,105 users, but after 12 weeks at the latest. Then wait 7 days so that the last users have their full window.
- **No early stopping.** Nobody looks at the metrics by group before the end, except for errors and group sizes. In the simulation, stopping at the first significant result of 12 weekly looks raises false alarms from 5% to 21%.
- **Group size check (sample ratio mismatch).** Chi-square test against 50 to 50 every week. If p < 0.001, stop and find the fault; do not read the result. With 4,210 users this means a smaller group of 1,998 or less.
- **Analysis.** Compare all assigned users, difference in shares with a 95% interval. New and returning visitors are reported separately for information only, not as new tests.
- **Traffic that looks automated.** Leave it out with a rule fixed before the start that uses only behaviour before the sign-in page.

## Decision rule

| Result on the form rate | Guardrails | Decision |
|---|---|---|
| **Positive:** 95% interval above 0 | The purchase bound stays above -3.5 points, and no guardrail interval is entirely below 0 | Roll out to 80% of users. Keep 20% on the old page for one more quarter and watch purchases |
| **Positive, but conflict:** a guardrail interval is entirely below 0 | | Do not roll out. More people reach the form but fewer do what follows. Find where they stop |
| **Positive, but unclear:** the purchase bound is at or below -3.5 points | | Hold. Do not call it a win. Repeat with more traffic, or stop |
| **Inconclusive:** interval includes 0 | Any | Keep the control. Do not extend the test. Effects above about 4 points are unlikely, so test the name and address form next |
| **Negative:** interval below 0 | Any | Keep the control and write down what was learned |

The purchase bound is the lower end of a one-sided 95% interval for the difference in purchase rate: variant minus control. The 3.5 points are an example: the business sets the limit, see below.

### What the purchase rule can and cannot protect against

The limit must come from the business, not from the sample size. The question to ask is: **how much loss a week could you accept without noticing it?** One point of the purchase rate is worth about $199 a week with cautious traffic. What each limit needs, so that a harmless change still passes in 80% of the tests:

| Limit | Loss a week at the limit, cautious | Users per group, cautious | Weeks, cautious | Weeks, optimistic |
|---|---|---|---|---|
| 1 point | $199 | 25,815 | 141 | 94 |
| 2 points | $397 | 6,454 | 36 | 24 |
| 2.5 points | $497 | 4,131 | 23 | 15 |
| 3 points | $596 | 2,869 | 16 | 11 |
| 3.5 points | $695 | 2,108 | 12 | 8 |
| 5 points | $993 | 1,033 | 6 | 4 |

These weeks are only for the purchase limit. The main measure needs 12 cautious weeks in any case, so a limit above 3.5 points does not make the test shorter.

If the business can accept only $206 a week, the gain it hopes for, the test would need 131 weeks. Then do not run it.

**The rest of this plan uses 3.5 points as an example.** It is the smallest limit that 12 cautious weeks can check. If the business sets another limit, take size and length from the table.

An earlier version of this plan asked for a two-sided 95% interval above -3 points. For this sample it was too strict: it would have stopped a change with no effect on purchases in 43% of the tests (cautious) or 48% (optimistic). The rule was changed before there was any test data. The bound is now one-sided, because only a fall matters here.

How often the purchase rule stops the rollout, from 200,000 simulated tests with 2,105 users per group:

| True change in purchase rate | First rule, cautious | New rule, cautious | First rule, optimistic | New rule, optimistic |
|---|---|---|---|---|
| None | 43% | 20% | 48% | 24% |
| Rise as expected (about 1 point) | 18% | 6% | 18% | 6% |
| Fall of 2 points | 89% | 71% | 90% | 73% |
| Fall of 3.5 points | 99% | 95% | 99% | 95% |

All parts of the decision rule together (form rate, purchases, payment page and revenue per user) lead to a rollout this often:

| True change in purchase rate, while the form rate rises as planned | Rollout, cautious | Rollout, optimistic |
|---|---|---|
| None | 68% | 72% |
| Rise as expected (about 1 point) | 77% | 87% |
| Fall of 2 points | 25% | 25% |
| Fall of 3.5 points | 3% | 4% |

The payment page rate is assumed to move in proportion to purchases, and the value of an order to stay the same. Errors at sign-in are not simulated.

- **It protects against** a fall of 3.5 points or more. Such a change passes the purchase rule in 5% of the tests.
- **It does not protect against** smaller falls. A true fall of 2 points passes the purchase rule in 29% of the tests (cautious) and leads to a rollout in 25%.
- **The gap is large compared with the gain.** A fall of 3.5 points would cost about $695 a week with cautious traffic; the expected gain is $206.
- **What the plan does instead:** the 20% who stay on the old page for another quarter. With as many users again, the one-sided margin of error shrinks from 2.3 to 1.8 points.

So a positive test means "more people reach the form, and a large fall in purchases is unlikely". It does not mean that purchases are safe. The business must set its limit before the start. If no test of a possible length can check it, do not run this test.

## Tracking to fix first

1. An event for the click on the checkout button in the basket. Only users who click it should enter the test.
2. An event when a user is assigned, with the version, sent once at the sign-in page.
3. Separate events for sign-in, new account, guest checkout and failed sign-in.
4. An error event with a reason, on the sign-in page and the form.
5. `purchase` always with order number and revenue. 450 purchases in this data have neither.
6. `add_to_cart` and `view_item` on every product page. They are not needed for this test, but for any test of product pages.
7. A filter for traffic that looks automated.

Before the start, run both groups with the same page for one week. Group sizes and rates must agree.

## Sources

[47](../sql/47_table_scripted_users.sql) users left out; [59](../sql/59_test_candidates.sql) users, successes and purchases per candidate; [58](../sql/58_signin_context.sql) pages before and after sign-in; [63](../sql/63_signin_to_form_by_visitor.sql) the direct way to the form (one session fewer than the query before it, because events at the same time are ordered differently); [67](../sql/67_signin_from_other_pages.sql) sign-in from ordinary pages;
[56](../sql/56_checkout_pages.sql) checkout pages; [test_plan.py](../src/test_plan.py) sample sizes, detectable effects and simulation. Results are in `results/test_*.csv`.
