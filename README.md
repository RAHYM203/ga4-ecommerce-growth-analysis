# Where do visits to an online store end before a purchase?

[![Offline build and tests](https://github.com/RAHYM203/ga4-ecommerce-growth-analysis/actions/workflows/check.yml/badge.svg)](https://github.com/RAHYM203/ga4-ecommerce-growth-analysis/actions/workflows/check.yml)

**[One-page memo](docs/executive_memo.pdf)** · [Findings](docs/findings.md) · [Plan for next quarter](docs/ab_test_plan.md) · [Data quality](docs/data_quality.md) · Dashboard: download the repository and open `docs/index.html`

Most people who visit an online store leave without buying. This project looks at where they drop out, using three months of data, and at what the store should do about it.

**The short answer:** they leave before the cart. Of 27,580 visits with a recorded product view, 26.2% went on to the cart and 7.4% ended with a purchase. No other step loses as many visits.

**What to do about it:** hold off on an A/B test. The data shows where people leave but not why, so the first job is to walk through the live checkout, repair the tracking and ask visitors what stopped them.

![Dashboard: 27,580 visits had a recorded product view, 7,231 reached the cart, 3,442 began checkout, 2,697 entered payment and 2,051 bought](docs/charts/dashboard.png)

*The data is Google's obfuscated GA4 sample from the Google Merchandise Store. The figures describe the sample, not how the store really performed.*

**Tools:** BigQuery SQL, Python (pandas, NumPy, SciPy, Matplotlib), HTML, CSS and JavaScript.

## Main findings

1. **Most visits end before checkout.** 73.8% of visits with a recorded product view did not go on to the cart. Of the visits that went on, 52.4% did not begin checkout.
2. **The payment step probably looked worse than it was.** In the raw data, 38.0% of checkouts that followed a product view stop before payment. Without traffic that looks automated, 21.6% stop. Total revenue barely moves ($337,952 against $335,826), so the sales figures alone would never have given this away.
3. **Returning visitors are the ones who buy.** From product view to purchase, 4.3% of new visitors finish, against 13.6% of returning visitors. Returning visitors make 62.5% of the visits that buy.
4. **New users rarely come back.** 2.15% return in the week after their first seven days, and 0.82% in week 4.
5. **The channel labels can't be trusted.** First visits that start with a Google ad click should be labelled paid search. They get that label no more often than other visits do (5.41% against 5.43%), so nobody should move a marketing budget because of it.
6. **Buying dropped before Christmas and only partly recovered.** 1.79% of visits bought up to 24 December and 0.87% afterwards. That may be normal for the season, but one season isn't enough to tell.

Funnel figures cover 26 November 2020 to 25 January 2021. Revenue and channels start on 1 November. Finding 4 uses first visits from 1 November and return visits up to 31 January.

**How exact is 26.2%?** Not very. Some carts were never recorded, and some of the basket pages people opened were empty. With an estimate for the missing carts, the share would be 30.0% to 31.9%. Whichever way it is counted, the product page loses the most visits.

**What is it worth?** Suppose the rate of one step rose by 5% of itself. The model then gives $3,633 of extra revenue for product page to cart and $5,712 for cart to checkout over 61 days. The second amount includes every visit with a cart, even without a product view. Both assume that visitors who are won back finish half as often as the rest. Use these amounts for a sense of scale, not to decide which step to fix first ([finding 2](docs/findings.md)).

## What to do

**Next quarter** (the data ends on 31 January 2021, so this means the quarter after that):

1. Go to the live site and try to check out without an account. The data hints that this was already possible. It wasn't tried for this project, because today's site may not work the way it did in early 2021.
2. Fix the tracking: record the checkout click, `add_to_cart` and every product view, send an order number with every purchase, and filter out traffic that looks automated.
3. Ask visitors why they leave product pages.

**Later, maybe:** test checkout without an account. If 7% more people reached the name and address form, that would bring about $206 to $611 a week, depending on whether traffic looks like it did after Christmas or like the average. The test needs 2,105 users per group and 14 weeks. It could also miss a loss bigger than the gain: up to $695 a week with the lower traffic and $1,627 with the average. It only makes sense if

- the store doesn't offer this yet,
- it costs less than $1,659 times the profit margin (with the traffic after Christmas, and half of that if you give the 7% only a 50% chance), and
- the business can live with that risk.

The [plan](docs/ab_test_plan.md) covers the sample size, the decision rules and the alternative, a shorter form.

## Data and method

- **Data:** [Google's obfuscated GA4 sample](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset), 1 November 2020 to 31 January 2021, with 4,295,584 events and 270,154 users. The funnel uses 247,496 visits. A user here is a browser or device, not a person, and a visit is a GA4 session.
- **Audit:** the data has 12 problems, listed with their size and how each one is handled. Two of them set the dates: most purchases after 25 January have no amount, and cart tracking only became reliable on 26 November.
- **Missing product views:** 22,396 visits opened a product page without a recorded view, most of them on one T-shirt page. Counting them too, 16.8% went on to the cart ([other versions](docs/findings.md)).
- **Automated traffic:** the filter was written after the payment problem showed up. It only looks at which product page a first visit opened, never at checkout or purchase.
- **Statistics:** confidence intervals come from 2,000 resamples of users. Comparisons are corrected for testing many groups at once, and the main conclusions were checked under 13 other definitions. The sample size of the test comes from a formula and was checked by simulation.
- **Second count:** a separate script counts the main results again from a public copy of the raw events, with a different rule for product pages. 25 of 26 counts are identical, and the other one differs by a single visit ([results](results/independent_recount.csv)). This checks the code. It can't show that the method is the right one.
- **Number checks:** tests compare every figure in the documents with the saved results and fail if a number has no source. They can't judge the words around it.

**SQL to read first**

| Query | What it does |
|---|---|
| [41_table_sessions.sql](sql/41_table_sessions.sql) | Turns events into one row per visit, with the shopping steps in time order |
| [48_view_funnel_sessions.sql](sql/48_view_funnel_sessions.sql) | Defines the funnel rules once, for the queries that count the main funnel |
| [55_funnel_without_scripts.sql](sql/55_funnel_without_scripts.sql) | Counts the main funnel for new and returning visitors |
| [59_test_candidates.sql](sql/59_test_candidates.sql) | Follows users for 7 days after each page that could be tested |

## Limits

- The sample is obfuscated, and Google doesn't say how.
- This is observational data from one holiday season. It shows where to look, not what causes what.
- There is no benchmark, so 26.2% could be low or perfectly normal for a store like this.
- The revenue gains rest on assumed improvements. They are not projected to a full year.
- The filter for automated traffic probably also removes 185 to 308 normal visitors out of 2,378, and some automated traffic may still be left.
- The data has no costs, refunds or error messages.

## Reproduce

Python 3.12 or newer. The offline build works without a Google account: it rebuilds the charts, memo and dashboard from `results/` and runs the document tests. GitHub does the same after every push. The bootstrap statistics need the BigQuery tables, so they are not recalculated offline.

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

## License

[MIT](LICENSE) for the code and text of this project. It does not cover Google's source data.
