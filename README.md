# Where do visits to an online store end before a purchase?

[![Offline build and tests](https://github.com/RAHYM203/ga4-ecommerce-growth-analysis/actions/workflows/check.yml/badge.svg)](https://github.com/RAHYM203/ga4-ecommerce-growth-analysis/actions/workflows/check.yml)

**[One-page memo](docs/executive_memo.pdf)** · [Findings](docs/findings.md) · [Plan for next quarter](docs/ab_test_plan.md) · [Data quality](docs/data_quality.md) · Dashboard: download the repository and open `docs/index.html`

An online store loses most of its visitors before they buy. This project finds the step where most visits end, and works out what the store should do first.

**The answer.** The biggest loss is between the product page and the cart. Of 27,580 visits with a recorded product view, 26.2% went on to the cart and 7.4% ended with a purchase.

The cart figure is not exact. Some carts are not recorded, and some basket pages were empty. With an estimate for the missing carts the share would be 30.0% to 31.9%. In every version the product page loses the most visits.

**The advice.** Do not start with an A/B test. First go through the live checkout, fix the tracking and ask visitors why they leave. The data shows where people leave, but not why.

![Dashboard: 27,580 visits had a recorded product view, 7,231 reached the cart, 3,442 began checkout, 2,697 entered payment and 2,051 bought](docs/charts/dashboard.png)

*The data is Google's obfuscated GA4 sample from the Google Merchandise Store. The figures describe the sample, not how the store really performed.*

**Tools:** BigQuery SQL, Python (pandas, NumPy, SciPy, Matplotlib), HTML, CSS and JavaScript.

## Main findings

Funnel figures cover 26 November 2020 to 25 January 2021. Revenue and channel figures start on 1 November. Finding 4 uses first visits from 1 November and return visits up to 31 January.

1. **Most visits end before checkout.** 73.8% of visits with a recorded product view did not go on to the cart. Of the visits that went on, 52.4% did not begin checkout.
2. **Part of the payment problem probably came from automated traffic.** In the raw data, 38.0% of checkouts that followed a product view stop before payment. Without traffic that looks automated, 21.6% stop. The filter was written after the problem was seen, but it does not look at checkout or purchase. Revenue hardly changes ($337,952 against $335,826), so a check of the sales total would not have shown this.
3. **Returning visitors buy far more often.** From product view to purchase, 4.3% of new visitors finish, against 13.6% of returning visitors. Returning visitors make 62.5% of the visits that buy.
4. **Few new users come back.** 2.15% return in the week after their first seven days, and 0.82% in week 4.
5. **Channels cannot be ranked.** First visits from a Google ad click are labelled paid search as often as all others (5.41% against 5.43%). The label does not show where people came from, so it should not guide a marketing budget.
6. **Buying began to fall before Christmas and partly recovered.** 1.79% of visits bought up to 24 December and 0.87% afterwards. With one season of data, nobody can say if this is normal.

**What is it worth?** If the rate of one step rose by 5% of itself, the model gives $3,633 of extra revenue for product page to cart and $5,712 for cart to checkout over 61 days. The second amount counts every visit with a cart, also those without a product view. It assumes that visitors won back finish half as often as others. The amounts show the scale. They do not say which step to fix first ([finding 2](docs/findings.md)).

## What to do

**Next quarter** (the one after the data ends, on 31 January 2021):

1. Try to check out on the live site without an account. There are signs that this was already possible. This project did not try it, because today's site may not work as it did in early 2021.
2. Record the checkout click, `add_to_cart` and every product view, send an order number with every purchase, and filter traffic that looks automated.
3. Ask visitors why they leave product pages.

**Later, maybe:** test checkout without an account. A success would bring about $206 to $611 a week, if 7% more people reach the name and address form. The lower figure belongs to the traffic after Christmas, the higher one to the average traffic. The test needs 2,105 users per group and 14 weeks. It could miss a loss larger than its gain: up to $695 a week with the lower traffic and $1,627 with the average. So run it only if

- the store does not offer this yet,
- it costs less than $1,659 times the profit margin (traffic as after Christmas; half of that if you give the 7% only a 50% chance), and
- the business accepts that risk.

The [plan](docs/ab_test_plan.md) has the sample size, the decision rules and the alternative, a shorter form.

## Data and method

- **Data:** [Google's obfuscated GA4 sample](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset), 1 November 2020 to 31 January 2021, 4,295,584 events, 270,154 users. The funnel uses 247,496 visits. A user is a browser or device, not a person. A visit is a GA4 session.
- **Audit:** 12 data problems, each with its size and treatment. Orders and revenue are used up to 25 January, because later purchases mostly have no amount. Funnels start on 26 November, when cart tracking became reliable.
- **Missing product views:** 22,396 visits opened a product page without a recorded view, most of them on one T-shirt page. Counting them too, 16.8% went on to the cart ([other versions](docs/findings.md)).
- **Statistics:** intervals from 2,000 resamples of users, corrections for many comparisons, and 13 robustness variants. The sample size of the test comes from a formula and was checked by simulation.
- **Second count:** the main results were counted again from a public copy of the raw events, in a second implementation with another rule for product pages. Both versions were written by the same AI assistant, so this checks the code and not the choice of method. 25 of 26 counts are identical, and the other one differs by a single visit ([results](results/independent_recount.csv)).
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

<details><summary>Check the main counts from raw events, without a Google account</summary>

This downloads a 1.8 GB copy of the sample that someone else published on Hugging Face, and takes a few minutes. The copy has no item details, so product results cannot be checked this way.

```bash
python -m pip install duckdb==2.0.1
curl -L -o ga4_events.csv https://huggingface.co/datasets/gizdevans/ga4-bq-flattened-data/resolve/main/full_flatten_data.csv
python src/independent_recount.py ga4_events.csv
```

</details>

<details><summary>Run everything from the raw data in BigQuery</summary>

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
| `src/` | Query runner, statistics, charts, memo, dashboard data, independent recount |
| `results/` | Saved query results and statistics |
| `docs/` | Findings, [metrics](docs/metrics.md), [decisions](docs/decisions.md), memo, dashboard |
| `tests/` | Table tests and number checks |

## How this was made

Claude, an AI assistant, wrote the SQL, code, charts and text and ran the reviews. Rahym wrote the brief and the quality rules, set up BigQuery and approved the fixes after the final review.

## License

[MIT](LICENSE) for the code and text of this project. It does not cover Google's source data.
