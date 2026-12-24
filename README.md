# Where do visits to an online store end before a purchase?

**[Open the live dashboard](https://rahym203.github.io/ga4-ecommerce-growth-analysis/)**

An analysis of Google's obfuscated GA4 sample from the Google Merchandise Store. The figures describe the sample, not the true performance of the store.

**Question.** At which step do most visits end, for which visitors, how much revenue is at stake, and what should the store do first next quarter?

**Answer.** The largest loss is between the product page and the cart: of 27,580 visits with a recorded product view, 26.2% went on to the cart and 7.4% ended with a purchase.
The store should first open its live checkout, fix the tracking and ask visitors why they leave, because the data cannot show whether checkout without an account already exists or why people leave.
A test of checkout without an account comes second, and only if it is missing: a success would bring only about $206 to $611 a week.

![Bar chart: 27,580 visits had a recorded product view, 7,231 reached the cart, 3,442 began checkout, 2,697 entered payment and 2,051 bought](docs/charts/funnel.png)

**Read more:** [one-page memo](docs/executive_memo.pdf) · [findings](docs/findings.md) · [plan for next quarter](docs/ab_test_plan.md) · [data quality](docs/data_quality.md)

**SQL to read first:** [sessions table](sql/41_table_sessions.sql) · [funnel](sql/55_funnel_without_scripts.sql) · [test candidates](sql/59_test_candidates.sql)

[![The dashboard: the main finding above a chart of the visits that reached each step](docs/charts/dashboard.png)](https://rahym203.github.io/ga4-ecommerce-growth-analysis/)

## Main findings

1. **Traffic that looks automated exaggerated the payment problem.** With it, 38.0% of checkouts that followed a recorded product view stop before payment; without it, 21.6% (26 November to 25 January). Revenue hardly changes ($337,952 against $335,826, 1 November to 25 January).
2. **Most visits end before checkout.** 73.8% of visits with a recorded product view did not go on to the cart afterwards. If a cart before the view counts too, it is 68.8%. Of the visits that went on, 52.4% did not begin checkout. Of all 20,573 cart visits, with or without a recorded view, 70.9% did not.
3. **New visitors drop out more at every step.** From product view to purchase, 4.3% finish, against 13.6% of returning visitors. Returning visitors make 62.5% of the visits that buy.
4. **Buying fell after Christmas and partly recovered.** 1.79% of visits bought up to 24 December and 0.87% afterwards. One season cannot show whether this is normal.
5. **Channels cannot be ranked.** First visits from a Google ad click are labelled paid search as often as others (5.41% against 5.43%), so the label does not show the real source.

## What to do

**First, next quarter:** open the live checkout, record the checkout click, `add_to_cart` and every product view, send an order number with every purchase, filter traffic that looks automated, and ask visitors why they leave product pages.

**Second, under conditions:** test checkout without an account.

| | |
|---|---|
| Run it only if | Guest checkout does not exist yet, it costs less than $2,148 times the profit margin, and the business accepts the weekly loss that the test can miss |
| Main measure | Share of users who go from the sign-in page to the information form within 7 days |
| Size | 2,105 users per group, to see a rise from 59.8% to 64.0% |
| Length | 14 weeks with traffic as after Christmas: 1 week with the same page for both groups, 12 weeks of test, 1 week of waiting. It does not fit in next quarter |
| What it can miss | A fall in purchases that costs up to $695 a week. A smaller limit needs more time: 23 weeks for $497 |

**Money.** $206 to $611 a week assumes a 7% lift, that the extra visitors buy half as often as others, and that everyone gets the change. After a success 1 in 5 users stay on the old page, so three months bring $2,148 of sales with the low figure. Even if the 7% lift is real, the test leads to a rollout in 77% of cases, so the expected value is about $1,659.

**Sign-in page or address form?** At the same 7% lift the form brings more money ($365 against $206 a week), its main measure shows it sooner (8 weeks against 12), and more of its visitors buy (59.5% against 37.5%). But the sign-in step can be removed, while a form can only be shortened: it would have to keep 17.4% of the people who leave there, against 10.4%. With the same safety limit it also needs longer in total, 17 weeks against 12. If guest checkout already exists, the form is the next candidate. The [plan](docs/ab_test_plan.md) compares both.

<details><summary>Safety limit: what the test can miss</summary>

Of 100 people who come from the cart to the sign-in page, about 30 buy today. The test only notices a fall to about 26.
A smaller fall can go unseen, so the business must first say how much loss a week it could accept. The [plan](docs/ab_test_plan.md) shows the users and weeks that each limit needs.

</details>

## Data and method

- **Data:** [Google's obfuscated GA4 sample](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset) from the Google Merchandise Store, 1 November 2020 to 31 January 2021, 4,295,584 events, 270,154 users. A user is a browser or device, not a person.
- **Audit first:** 12 data problems, each with its size and treatment. Orders and revenue are used up to 25 January, because later purchases mostly have no amount. Funnels start on 26 November, when cart tracking became reliable.
- **Product views are incomplete.** Of 247,496 visits, 49,976 opened a product page. For 22,396 of these no product view was recorded, most of them on one T-shirt page. Counting all 49,976, 16.8% went on to the cart ([why](docs/data_quality.md)).
- **SQL** in BigQuery for sessions, orders and funnels. **Python** for statistics: intervals from 2,000 resamples of users, corrections for many comparisons, and 13 robustness variants.
- **Test plan:** sample size by formula, confirmed by simulation.
- **Tests** compare the figures in the documents with the saved results, and fail if a document holds a number that is neither checked nor on a short list of fixed values. They cannot tell whether the words around a number are right.

## How this was made

Claude, an AI assistant, wrote the SQL, the code, the charts and the text, and ran the reviews.
Rahym wrote the brief and its quality rules, set up the BigQuery access and approved the fixes made after the final review.
The commits name Claude as co-author.

## Limits

- The sample is obfuscated. How Google changed it is not known.
- This is observational data from one holiday season. It shows where to look, not what causes what.
- Revenue gains rest on assumed improvements and are not projected to a year.
- The rule for traffic that looks automated probably removes 185 to 308 normal visitors out of 2,378, and other such traffic may remain.
- There are no costs, refunds or error messages in the data.

## Reproduce

Python 3.12 or newer. Tested with Python 3.14 on Windows. The offline build needs no Google account. It rebuilds the charts, memo and dashboard from `results/` and runs the document tests. The bootstrap statistics are not recalculated offline: they need the tables from BigQuery.

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python build.py --offline
```

macOS or Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py --offline
```

To run everything from the raw data, use your own Google Cloud project. The free BigQuery sandbox is enough (PowerShell; in bash use `export NAME=value`):

```powershell
gcloud auth application-default login
$env:GCP_PROJECT = "your-project-id"
$env:MAX_LOGGED_GB = "200"
.venv\Scripts\python build.py
```

The full run reads about 54 GB. Every query is dry-run and logged in `results/query_log.csv`, and the runner stops before the logged total passes the limit. The log already contains the queries of this project; names that start with `review_` are independent checks.

| Folder | Content |
|---|---|
| `sql/` | Queries: 00 to 31 audit, 40 to 47 tables, 50 to 68 analysis |
| `src/` | Query runner, statistics, charts, memo, dashboard data |
| `results/` | Saved query results and statistics |
| `docs/` | Findings, [metrics](docs/metrics.md), [decisions](docs/decisions.md), memo, dashboard |
| `tests/` | Table tests and number checks |

## License

[MIT](LICENSE) for the code and text of this project. It does not cover Google's source data.
