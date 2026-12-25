"""Count the main results a second time, from a public copy of the raw events, without BigQuery or a Google account.

python -m pip install duckdb==2.0.1
curl -L -o ga4_events.csv https://huggingface.co/datasets/gizdevans/ga4-bq-flattened-data/resolve/main/full_flatten_data.csv
python src/independent_recount.py ga4_events.csv

The copy (1.8 GB) was made by someone else and has one row per event. It leaves out the items, so two rules differ from the
project's SQL. That makes this a second implementation and not a rerun of the same code:
- Product page: an address with view_item events where no list event (add_to_cart, select_item, view_item_list) ever happened.
  The project uses "view_item without items" instead (sql/41).
- Order: the copy has only the shortened order ID, so orders are compared under the "short ID" definition of docs/data_quality.md.
The interval comes from a formula (delta method, clustered by user), where the project uses a bootstrap.

It also estimates how many carts the main funnel cannot see (hidden_carts below).

Writes results/independent_recount.csv and results/hidden_carts.csv, and stops with an error if a count differs by more than 0.1%.
"""

import sys

import duckdb
import numpy as np
import pandas as pd

from common import FUNNEL_WINDOW, RESULTS, SCRIPT_END, SCRIPT_PRODUCT

FUNNEL = {"product view": "V", "cart": "V.*[AB]", "checkout": "V.*[AB].*K", "payment": "V.*[AB].*K.*P", "purchase": "V.*[AB].*K.*P.*O"}
DAY = 86_400_000_000


def saved(name):
    return pd.read_csv(RESULTS / f"{name}.csv")


def load(db, path):
    db.execute(
        r"""
        CREATE TABLE events AS
        SELECT
            strptime(event_date, '%Y%m%d')::DATE AS day, event_name, event_timestamp::BIGINT AS ts,
            user_pseudo_id AS u, ga_session_id AS sid, ga_session_number::INT AS snum,
            ecom_revenue_usd::DOUBLE AS revenue, ecom_unique_items IS NULL AS no_items, NULLIF(ecom_transaction_id, '(not set)') AS short_id, page_title AS title,
            regexp_replace(regexp_extract(page_location, '^https?://[^/]+/([^?#]*)', 1), '/$', '') AS path
        FROM read_csv(?, all_varchar = true, header = true)
        WHERE event_name <> 'event_name'  -- the header is repeated inside the file
        """,
        [path],
    )
    db.execute(
        """
        CREATE TABLE product_paths AS
        SELECT path FROM events WHERE path <> '' GROUP BY path
        HAVING bool_or(event_name = 'view_item') AND NOT bool_or(event_name IN ('add_to_cart', 'select_item', 'view_item_list'))
        """
    )
    db.execute(
        """
        CREATE TABLE sessions AS
        WITH steps AS (
            SELECT *, CASE
                WHEN event_name = 'view_item' AND path IN (FROM product_paths) THEN 'V'
                WHEN event_name = 'add_to_cart' THEN 'A'
                WHEN event_name = 'page_view' AND path LIKE '%basket.html' THEN 'B'
                WHEN event_name = 'begin_checkout' THEN 'K'
                WHEN event_name = 'add_payment_info' THEN 'P'
                WHEN event_name = 'purchase' THEN 'O'
            END AS step
            FROM events
        )
        SELECT u, sid, min(day) AS day, max(snum) AS snum,
            coalesce(string_agg(step, '' ORDER BY ts, strpos('VABKPO', step)), '') AS steps
        FROM steps GROUP BY u, sid
        """
    )
    db.execute(
        """
        CREATE TABLE automated AS
        SELECT DISTINCT s.u FROM sessions AS s JOIN events AS e USING (u, sid)
        WHERE s.snum = 1 AND s.day <= strptime(?, '%Y%m%d')::DATE AND e.event_name = 'view_item' AND contains(e.title, ?)
        """,
        [SCRIPT_END, SCRIPT_PRODUCT],
    )


def recount(db):
    """Yield measure, saved value, second count."""
    ids, purchases, orders = saved("10_session_ids").iloc[0], saved("12_purchase_ids").iloc[0], saved("16_order_definitions")
    t = (
        db.sql(
            """
        SELECT count(*) AS events, count(DISTINCT u) AS users, count(DISTINCT (u, sid)) AS sessions,
            count(*) FILTER (event_name = 'purchase') AS purchases, sum(revenue) FILTER (event_name = 'purchase') AS revenue
        FROM events
        """
        )
        .df()
        .iloc[0]
    )
    yield "events", ids.events, t.events
    yield "users", ids.users, t.users
    yield "visits", ids.user_session_pairs, t.sessions
    yield "purchase events", purchases.purchase_events, t.purchases
    yield "revenue of all purchase events", purchases.revenue_usd, t.revenue
    short = orders[orders.definition.str.contains("ecommerce.transaction_id", regex=False) & orders.period.str.startswith("A ")].iloc[0]
    o = (
        db.sql(
            """
        SELECT count(*) AS orders, sum(revenue) AS revenue FROM (
            -- as in sql/16: a short ID that covers several orders counts once, with its highest revenue
            SELECT max(revenue) AS revenue FROM events WHERE event_name = 'purchase' AND short_id <> '' GROUP BY short_id
        )
        """
        )
        .df()
        .iloc[0]
    )
    yield "orders by short ID", short.orders, o.orders
    yield "revenue by short ID", short.revenue_usd, o.revenue
    yield "users that look automated", saved("scripted_totals").users[0], db.sql("SELECT count(*) FROM automated").fetchall()[0][0]

    s = db.execute(
        "SELECT * FROM sessions WHERE day BETWEEN strptime(?, '%Y%m%d')::DATE AND strptime(?, '%Y%m%d')::DATE", FUNNEL_WINDOW
    ).df()
    s = s[~s.u.isin(db.sql("SELECT u FROM automated").df().u)]
    s["visitor"] = np.where(s.snum == 1, "new", "returning")
    main = saved("55_funnel_without_scripts").set_index("visitor")
    yield "visits in the funnel period", main.sessions.sum(), len(s)
    for step, pattern in FUNNEL.items():
        s[step] = s.steps.str.contains(pattern)
        for visitor in ("new", "returning"):
            yield f"funnel, {step}, {visitor} visitors", main[step.replace(" ", "_")][visitor], s[step][s.visitor == visitor].sum()
    empty = db.sql("SELECT DISTINCT u, sid FROM events WHERE event_name = 'view_item' AND no_items").df()
    empty = s.merge(empty, on=["u", "sid"])
    yield "funnel, product view, new visitors, by empty item count", main["product_view"]["new"], (empty.visitor == "new").sum()
    yield "visits that bought, any path", main.all_purchase_sessions.sum(), s.steps.str.contains("O").sum()

    by_user = s.groupby("u")[["product view", "cart"]].sum()
    rate = by_user["cart"].sum() / by_user["product view"].sum()
    error = np.sqrt(((by_user["cart"] - rate * by_user["product view"]) ** 2).sum()) / by_user["product view"].sum()
    b = saved("funnel_rates").query("dimension == 'all' and from_step == 'view' and to_step == 'cart'").iloc[0]
    yield "product view to cart, lower end of the interval", b.low, rate - 1.96 * error
    yield "product view to cart, upper end of the interval", b.high, rate + 1.96 * error

    back = db.sql(
        """
        WITH new_users AS (
            SELECT u, min(day) AS first_day FROM events
            WHERE event_name = 'first_visit' AND u NOT IN (FROM automated) GROUP BY u
        )
        SELECT date_trunc('week', first_day)::DATE::VARCHAR AS cohort, (s.day - first_day) // 7 AS week, count(DISTINCT u) AS returned
        FROM new_users JOIN sessions AS s USING (u) WHERE s.day >= first_day GROUP BY ALL
        """
    ).df()
    r = saved("retention_weekly").merge(
        back, left_on=["cohort_week_start", "week"], right_on=["cohort", "week"], suffixes=("", "_2"), how="left"
    )
    for week in (1, 4):
        k = r[r.week == week]
        yield f"new users who came back in week {week}", k.returned.sum(), k.returned_2.sum()

    full = saved("59_test_candidates").query("candidate == 'sign-in page' and period == 'full'")
    x = (
        db.execute(
            """
        WITH pages AS (
            SELECT u, ts, day, path, lag(path) OVER (PARTITION BY u, sid ORDER BY ts) AS before
            FROM events WHERE event_name = 'page_view'
        ),
        eligible AS (
            SELECT u, min(ts) AS t0 FROM pages
            WHERE path = 'signin.html' AND before LIKE '%basket.html' AND day BETWEEN '2020-11-26' AND '2021-01-18'
                AND u NOT IN (FROM automated)
            GROUP BY u
        )
        SELECT count(DISTINCT u) AS users,
            count(DISTINCT u) FILTER (event_name = 'page_view' AND path LIKE '%yourinfo.html') AS form,
            count(DISTINCT u) FILTER (event_name = 'purchase') AS buyers
        FROM eligible LEFT JOIN events AS e USING (u) WHERE e.ts BETWEEN t0 AND t0 + 7 * ?
        """,
            [DAY],
        )
        .df()
        .iloc[0]
    )
    yield "test: users who reach the sign-in page from the basket", full.users.sum(), x.users
    yield "test: users who then reach the form", full.successes.sum(), x.form
    yield "test: users who then buy", full.buyers.sum(), x.buyers


def hidden_carts(db):
    """Estimate the visits that added a product on its own page and never opened the basket. The data has no event for them.

    Adds from a list are recorded, so they show how often people add something and then never open the basket. The estimate
    gives visits with a basket page but no add from a list the same habit. It treats all of them as product page adds, although
    some baskets were empty, so it is closer to an upper limit.
    """
    v = db.execute(
        """
        SELECT
            count(*) FILTER (steps LIKE '%V%') AS views,
            count(*) FILTER (regexp_matches(steps, 'V.*[AB]')) AS carts,
            count(*) FILTER (regexp_matches(steps, 'V.*[AB].*K')) AS checkouts,
            count(*) FILTER (regexp_matches(steps, 'V.*A')) AS adds_after_view,
            count(*) FILTER (regexp_matches(steps, 'V.*A') AND NOT regexp_matches(steps, 'V.*A.*B')) AS adds_after_view_no_basket,
            count(*) FILTER (steps LIKE '%A%') AS adds,
            count(*) FILTER (steps LIKE '%A%' AND NOT regexp_matches(steps, 'A.*B')) AS adds_no_basket
        FROM sessions
        WHERE day BETWEEN strptime(?, '%Y%m%d')::DATE AND strptime(?, '%Y%m%d')::DATE AND u NOT IN (FROM automated)
        """,
        FUNNEL_WINDOW,
    ).df()
    v = v.iloc[0]
    basket_only = v.carts - v.adds_after_view
    out = []
    for name, adds, unseen in (
        ("adds after a product view", v.adds_after_view, v.adds_after_view_no_basket),
        ("all adds from a list", v.adds, v.adds_no_basket),
    ):
        share = unseen / adds
        carts = v.carts + basket_only * share / (1 - share)
        out.append(
            {
                "habit_from": name,
                "visits_with_add": adds,
                "no_basket_page_later": unseen,
                "share": share,
                "visits_with_basket_page_only": basket_only,
                "estimated_carts": carts,
                "view_to_cart": carts / v.views,
                "cart_to_checkout": v.checkouts / carts,
            }
        )
    return pd.DataFrame(out)


def main(path):
    db = duckdb.connect()
    load(db, path)
    hidden = hidden_carts(db)
    hidden.round(6).to_csv(RESULTS / "hidden_carts.csv", index=False, lineterminator="\n")
    print(hidden.T.to_string())
    out = pd.DataFrame(recount(db), columns=["measure", "project", "second_count"])
    out["difference"] = out.second_count / out.project - 1
    guest = db.sql(
        "SELECT count(DISTINCT (u, sid)) FROM events WHERE event_name = 'page_view' AND path LIKE 'guestregister.html%'"
    ).fetchall()[0][0]
    out.loc[len(out)] = ["visits to an address that starts with guestregister.html (not in the project's SQL)", None, guest, None]
    out.round(6).to_csv(RESULTS / "independent_recount.csv", index=False, lineterminator="\n")
    print(out.to_string())
    counts = out[~out.measure.str.contains("interval")].dropna()
    ends = out[out.measure.str.contains("interval")]
    wrong = counts[counts.difference.abs() > 0.001]
    assert wrong.empty, f"Counts that differ by more than 0.1%:\n{wrong}"
    assert ((ends.project - ends.second_count).abs() < 0.001).all(), "The interval differs by 0.1 points or more"
    exact = (counts.difference == 0).sum()
    print(f"\n{exact} of {len(counts)} counts are identical, the largest difference is {counts.difference.abs().max():.3%}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
