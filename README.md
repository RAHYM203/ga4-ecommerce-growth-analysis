# Where do visits to an online store end before a purchase?

[![Offline build and tests](https://github.com/RAHYM203/ga4-ecommerce-growth-analysis/actions/workflows/check.yml/badge.svg)](https://github.com/RAHYM203/ga4-ecommerce-growth-analysis/actions/workflows/check.yml)

**[Live dashboard](https://rahym203.github.io/ga4-ecommerce-growth-analysis/)** · [One-page memo](docs/executive_memo.pdf) · [Findings](docs/findings.md) · [Plan for next quarter](docs/ab_test_plan.md) · [Data quality](docs/data_quality.md)

A funnel analysis of Google's obfuscated GA4 sample from the Google Merchandise Store. The figures describe the sample, not the true performance of the store.

**Tools:** BigQuery SQL, Python (pandas, NumPy, SciPy, Matplotlib), HTML, CSS and JavaScript.

**Question.** At which step do most visits end, for which visitors, how much revenue is at stake, and what should the store do first?

**Answer.** The largest loss is between the product page and the cart: of 27,580 visits with a recorded product view, 26.2% went on to the cart and 7.4% ended with a purchase.
The store should first open its live checkout, fix the tracking and ask visitors why they leave. The data cannot show why people leave, or whether checkout without an account already exists.

[![Dashboard: 27,580 visits had a recorded product view, 7,231 reached the cart, 3,442 began checkout, 2,697 entered payment and 2,051 bought](docs/charts/dashboard.png)](https://rahym203.github.io/ga4-ecommerce-growth-analysis/)

## Main findings

- **Most visits end before checkout.** 73.8% of visits with a recorded product view did not go on to the cart afterwards. If a cart before the view counts too, it is 68.8%. Of the visits that went on, 52.4% did not begin checkout.
- **Revenue does not point to one step.** If a step rate rose by 5% of itself, the model gives $3,633 of extra revenue for product page to cart and $5,712 for cart to checkout (26 November to 25 January). It assumes that visitors won back finish half as often as others. The amounts show scale and are not a ranking ([finding 2](docs/findings.md)).
- **Traffic that looks automated exaggerated the payment problem.** With it, 38.0% of checkouts that followed a recorded product view stop before payment; without it, 21.6% (26 November to 25 January). Revenue hardly changes ($337,952 against $335,826, 1 November to 25 January).
- **New visitors drop out more at every step.** From product view to purchase, 4.3% finish, against 13.6% of returning visitors. Returning visitors make 62.5% of the visits that buy.
- **Buying began to fall before Christmas and partly recovered.** 1.79% of visits bought up to 24 December and 0.87% afterwards. One season cannot show whether this is normal.
- **Channels cannot be ranked.** First visits from a Google ad click are labelled paid search as often as others (5.41% against 5.43%), so the label does not show the real source.

## What to do

The advice starts where the data ends, on 31 January 2021. "Next quarter" is the quarter after that.

**First, next quarter:** open the live checkout, record the checkout click, `add_to_cart` and every product view, send an order number with every purchase, filter traffic that looks automated, and ask visitors why they leave product pages.

**Later, under conditions:** test checkout without an account. Run the test only if

- the store does not offer this yet,
- it costs less than $2,148 times the profit margin, and
- the business accepts that a fall in purchases of up to $695 a week could go unseen.

A success would bring about $206 to $611 a week, if 7% more people reach the name and address form and the extra visitors buy half as often as others. The test needs 2,105 users per group and 14 weeks with traffic as after Christmas, so it does not fit in next quarter. The [plan](docs/ab_test_plan.md) explains the limits, the sample size and the alternative, a shorter form.

## How this was made

Claude, an AI assistant, wrote the SQL, code, charts and text and ran the reviews. Rahym wrote the brief and the quality rules, set up BigQuery and approved the fixes after the final review.

## Data and method

- **Data:** [Google's obfuscated GA4 sample](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset), 1 November 2020 to 31 January 2021, 4,295,584 events, 270,154 users. A user is a browser or device, not a person. A visit is a GA4 session.
- **Audit:** 12 data problems, each with its size and treatment. Orders and revenue are used up to 25 January, because later purchases mostly have no amount. Funnels start on 26 November, when cart tracking became reliable.
- **Missing product views:** of 247,496 visits, 49,976 opened a product page. For 22,396 of these no product view was recorded, most of them on one T-shirt page. Counting all 49,976, 16.8% went on to the cart ([problem 12](docs/data_quality.md)).
- **Statistics:** intervals from 2,000 resamples of users, corrections for many comparisons, and 13 robustness variants. The sample size of the test comes from a formula and was checked by simulation.
- **Number checks:** tests compare the figures in the documents with the saved results, and fail if a document holds a number without a source. They cannot tell whether the words around a number are right.

**SQL to read first**

| Query | What it does |
|---|---|
| [41_table_sessions.sql](sql/41_table_sessions.sql) | Turns events into one row per visit, with the shopping steps in time order |
| [48_view_funnel_sessions.sql](sql/48_view_funnel_sessions.sql) | Defines the funnel rules once, for the queries that count the main funnel |
| [55_funnel_without_scripts.sql](sql/55_funnel_without_scripts.sql) | Counts the main funnel for new and returning visitors |
| [59_test_candidates.sql](sql/59_test_candidates.sql) | Follows users for 7 days after each page that could be tested |

## Limits

- The sample is obfuscated. How Google changed it is not known.
- This is observational data from one holiday season. It shows where to look, not what causes what.
- There is no benchmark, so the data cannot say whether 26.2% is low for a store like this.
- Revenue gains rest on assumed improvements and are not projected to a year.
- The rule for traffic that looks automated probably removes 185 to 308 normal visitors out of 2,378, and other such traffic may remain.
- There are no costs, refunds or error messages in the data.

## Reproduce

Python 3.12 or newer. The offline build needs no Google account. It rebuilds the charts, memo and dashboard from `results/` and runs the document tests. GitHub runs the same build after every push. The bootstrap statistics are not recalculated offline, because they need the tables from BigQuery.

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

<details><summary>Run everything from the raw data</summary>

Use your own Google Cloud project. The free BigQuery sandbox is enough (PowerShell; in bash use `export NAME=value`):

```powershell
gcloud auth application-default login
$env:GCP_PROJECT = "your-project-id"
$env:MAX_LOGGED_GB = "200"
.venv\Scripts\python build.py
```

The full run reads about 54 GB. Every query is dry-run and logged in `results/query_log.csv`, and the runner stops before the logged total passes the limit. The log already contains the queries of this project; names that start with `review_` are independent checks.

</details>

| Folder | Content |
|---|---|
| `sql/` | Queries: 00 to 31 audit, 40 to 48 tables and one view, 50 to 69 analysis |
| `src/` | Query runner, statistics, charts, memo, dashboard data |
| `results/` | Saved query results and statistics |
| `docs/` | Findings, [metrics](docs/metrics.md), [decisions](docs/decisions.md), memo, dashboard |
| `tests/` | Table tests and number checks |

## License

[MIT](LICENSE) for the code and text of this project. It does not cover Google's source data.
