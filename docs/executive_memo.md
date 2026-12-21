# Where visits end before a purchase, and what to test first

*Google's obfuscated GA4 sample from the Google Merchandise Store, 26 November 2020 to 25 January 2021. The figures do not show the store's true performance.*

**Recommendation.** Test checkout without an account, but only if the live site does not already offer it and it is cheap to build. It is a close call; a shorter name and address form is the next choice.

**What we found**

- The largest loss is before the cart. Of 27,580 visits with a recorded product view, 7,231 went on to the cart and 2,051 to a purchase. We have no test for this yet: product pages do not record cart adds.
- People at the sign-in page are closer to buying. In 5,877 visits they came straight from the cart; 1,894 of these did not reach the name and address form.
- Automated visits made payment look worse than it is: 38% of checkouts after a product view stopped there, without them 22%.

**Money at stake**

Even a success is small: $206 more sales a week with the traffic after Christmas, $611 with the average of 26 November to 18 January. This assumes that 7% more people reach the form and that the extra people buy half as often as others. In three months the low figure is $2,684. Sales were $245,086 in 61 days.

**Risks**

- More people on the form does not prove more sales: the test can rule out only a fall in buyers from 29.7% to 26.2% (3.5 points, our safety limit). A loss of almost $695 a week could go unseen, so 1 in 5 users should keep the old page for another quarter.
- With this lower traffic the test needs 12 weeks, plus one for late purchases.
- The data cannot show which channel, country or device works best.

**Decision needed**

1. Check the live site: the data suggests that guest checkout may exist.
2. Set a cost limit: at most $2,684 times your profit margin.
3. Accept or reject the safety limit. If you reject it, do not test.
