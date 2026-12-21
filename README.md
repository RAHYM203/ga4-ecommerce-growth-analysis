# Where do visits to an online store end before a purchase?

An analysis of Google's obfuscated GA4 sample from the Google Merchandise Store. The figures describe the sample, not the true performance of the store.

**Question.** At which step do most visits end, for which visitors, how much revenue is at stake, and what should the store test first next quarter?

**Answer.** Most visits end before payment: of 27,580 visits with a recorded product view, 26.2% reached the cart and 7.4% ended with a purchase.
Automated traffic made the payment step look much worse than it is, and new visitors finish far less often than returning ones (4.3% against 13.6%).
The best first test is checkout without an account, but it is worth only about $206 to $611 a week, so check the live site and the cost first: not running it is a realistic result.

Another 22,396 visits opened a product page without a recorded view, most of them on one T-shirt page. Counting every visit, 16.8% reach the cart ([why](docs/data_quality.md)).

![Bar chart: 27,580 visits had a recorded product view, 7,231 reached the cart, 3,442 began checkout, 2,697 entered payment and 2,051 bought](docs/charts/funnel.png)

**Read more:** [one-page memo](docs/executive_memo.pdf) · [findings](docs/findings.md) · [test plan](docs/ab_test_plan.md) · [data quality](docs/data_quality.md) · dashboard: live link pending publication, until then open `docs/index.html` from a copy of this repository

## Main findings

1. **Automated visits exaggerated the payment problem.** With them, 38.0% of checkouts stop before payment; without them, 21.6% (26 November to 25 January). Revenue hardly changes ($337,952 against $335,826, 1 November to 25 January).
2. **Most visits end before checkout.** 73.8% of visits with a recorded product view never reach the cart, and 52.4% of carts never begin checkout. In 5,877 visits people came to the sign-in page straight from the cart, and 1,894 of these never reached the information form.
3. **New visitors drop out more at every step.** They make most visits, but returning visitors make 62.5% of the visits that buy.
4. **Buying fell after Christmas and partly recovered.** 1.79% of visits bought up to 24 December and 0.87% afterwards. One season cannot show whether this is normal.
5. **Channel, country and device cannot be compared.** Their values behave as if assigned independently of what people do. First visits from a Google ad click are labelled paid search as often as others (5.41% against 5.43%).

## The test

| | |
|---|---|
| Change | Continue to checkout without an account |
| Main measure | Share of users who go from the sign-in page to the information form within 7 days |
| Smallest effect planned for | From 59.8% to 64.0% |
| Size | 2,105 users per group |
| Length | 12 weeks with traffic as after Christmas, 7 weeks with the average of the full period, plus 1 week of waiting |

The $206 to $611 a week assumes a 7% lift and that the extra visitors buy half as often as others. Over three months that is $2,684 to $7,938 of revenue, before costs. If building it costs more, do not run the test.

This measure is an early step. It does not prove more revenue. Purchases are a safety check that can rule out only a fall of 3.5 points or more; the [plan](docs/ab_test_plan.md) shows what it can miss. The test is only worth running if the store accepts that limit. The data suggests that checkout without an account may already exist, so look at the live site first.

## Data and method

- **Data:** [Google's obfuscated GA4 sample](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset) from the Google Merchandise Store, 1 November 2020 to 31 January 2021, 4,295,584 events, 270,154 users. A user is a browser or device, not a person.
- **Audit first:** 12 data problems, each with its size and treatment. Orders and revenue are used up to 25 January, because later purchases mostly have no amount. Funnels start on 26 November, when cart tracking became reliable.
- **SQL** in BigQuery for sessions, orders and funnels. **Python** for statistics: intervals from 2,000 resamples of users, corrections for many comparisons, and 12 robustness variants.
- **Test plan:** sample size by formula, confirmed by simulation.
- **Tests** compare every number in the documents with the saved results.

## Limits

- The sample is obfuscated. How Google changed it is not known.
- This is observational data from one holiday season. It shows where to test, not what causes what.
- Revenue gains rest on assumed improvements. They are for the observed days and are not projected to a year.
- The rule for automated traffic probably removes 185 to 308 normal visitors out of 2,378, and other scripts may remain.
- There are no costs, refunds or error messages in the data.

## Reproduce

Python 3.12 or newer. Tested with Python 3.14 on Windows.

```
python -m venv .venv
.venv\Scripts\activate            (macOS or Linux: source .venv/bin/activate)
pip install -r requirements.txt
python build.py --offline
```

This rebuilds the charts, memo and dashboard from `results/` and runs the document tests. No Google account is needed. The bootstrap statistics are not recalculated offline: they need the tables from BigQuery.

To run everything from the raw data, use your own Google Cloud project. The free BigQuery sandbox is enough:

```
gcloud auth application-default login
set GCP_PROJECT=your-project-id   (PowerShell: $env:GCP_PROJECT = "your-project-id")
set MAX_LOGGED_GB=200             (PowerShell: $env:MAX_LOGGED_GB = "200")
python build.py
```

The full run reads about 53 GB. Every query is dry-run and logged in `results/query_log.csv`, and the runner stops before the logged total passes the limit. The log already contains the queries of this project; names that start with `review_` are independent checks.

| Folder | Content |
|---|---|
| `sql/` | Queries: 00 to 31 audit, 40 to 46 tables, 50 to 65 analysis |
| `src/` | Query runner, statistics, charts, memo, dashboard data |
| `results/` | Saved query results and statistics |
| `docs/` | Findings, [metrics](docs/metrics.md), [decisions](docs/decisions.md), memo, dashboard |
| `tests/` | Table tests and number checks |
