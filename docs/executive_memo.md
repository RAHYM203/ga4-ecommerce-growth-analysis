# Where visits end before a purchase, and what to test first

*Google's obfuscated GA4 sample from the Google Merchandise Store, 26 November 2020 to 25 January 2021. The figures do not show the store's true performance.*

**Recommendation.** Next quarter, test checkout without an account. First, check the live site: it may already be possible.

**What we found**

- Most visits end before payment. Of 27,580 visits that opened a product page, 7,231 reached the cart and 2,051 ended with a purchase.
- Many visits stop at the sign-in page. In 5,877 visits people came to it straight from the cart; 1,894 of these never reached the next page. We do not know why.
- A payment problem in the raw data was mostly not real. Automated visits made it look as if 38% of checkouts stopped before payment. Without them it is 22%.

**Money at stake**

The gain is small. Improving any one step by 5% would have brought about $3,633 to $5,713 more in 61 days, when sales were $245,086. The 5% is an assumption, and the amounts cannot be added. If the test works as planned, it is worth $206 to $611 a week, so it must be cheap to build.

**Risks**

- More people on the next page does not prove more sales. The test can rule out only a large fall: 3.5 percentage points or more in the share of users who buy, now about 30%. A smaller fall could go unseen and cost more than the gain, so 1 in 5 users should keep the old page for another quarter.
- After Christmas traffic is lower, so the test needs 12 weeks plus one of waiting.
- Fewer people may create an account.
- Some values are hidden or changed. The data cannot show which advertising channel, country or device works best.

**Decision needed**

1. Check the live site and get a cost estimate.
2. Set a cost limit for a gain of this size.
3. Accept or reject the 3.5-point safety limit. If it is too wide, do not run this test.
