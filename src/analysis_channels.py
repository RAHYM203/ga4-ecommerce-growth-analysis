"""Part C: channels by user, under both channel rules, and why the session source is missing."""

import numpy as np
import pandas as pd

from common import *


def channels():
    users, orders = clean(load("users")), load("orders")
    users = users[users.first_day <= REVENUE_WINDOW[1]]
    o = orders[orders.day <= REVENUE_WINDOW[1]].groupby("user_key").agg(orders=("order_id", "size"), revenue=("revenue", "sum"))
    u = users.merge(o, left_on="user_key", right_index=True, how="left").fillna({"orders": 0, "revenue": 0})
    rows, tests = [], []
    for rule in ("channel", "channel_alt"):
        names, columns = sorted(u[rule].unique()), {"revenue": u.revenue}
        for g in names:
            m = (u[rule] == g).to_numpy()
            columns.update(
                {
                    (g, "users"): m,
                    (g, "buyers"): m & (u.orders > 0).to_numpy(),
                    (g, "orders"): m * u.orders.to_numpy(float),
                    (g, "revenue"): m * u.revenue.to_numpy(float),
                }
            )
        t, d = user_bootstrap(u.user_key, columns)
        metrics = {"conversion": ("buyers", "users"), "revenue_per_user": ("revenue", "users"), "average_order": ("revenue", "orders")}
        for g in names:
            r = {"rule": rule, "channel": g, **{k: t[g, k] for k in ("users", "buyers", "orders", "revenue")}}
            for k, (a, b) in metrics.items():
                r[k] = t[g, a] / t[g, b]
                r[k + "_low"], r[k + "_high"] = interval(d[g, a] / d[g, b])
            r["revenue_share"] = t[g, "revenue"] / t["revenue"]
            r["revenue_share_low"], r["revenue_share_high"] = interval(d[g, "revenue"] / d["revenue"])
            rows.append(r)
            if g != "Organic search":
                for k, (a, b) in metrics.items():
                    est = t[g, a] / t[g, b] - t["Organic search", a] / t["Organic search", b]
                    diff = d[g, a] / d[g, b] - d["Organic search", a] / d["Organic search", b]
                    tests.append(
                        {
                            "rule": rule,
                            "channel": g,
                            "metric": k,
                            "difference_from_organic": est,
                            "low": interval(diff)[0],
                            "high": interval(diff)[1],
                            "p": p_value(est, diff),
                        }
                    )
    save(pd.DataFrame(rows), "channels")
    tests = pd.DataFrame(tests)
    tests["p_holm"] = tests.groupby("rule").p.transform(holm)
    save(tests, "channel_differences")


def missing_source():
    s = sessions_with_context(REVENUE_WINDOW)
    s["missing"] = s.session_source.isna()
    s["events_in_session"] = pd.cut(
        s.events.astype(int), [0, 2, 3, 5, 10, 20, 50, 10**6], labels=["1-2", "3", "4-5", "6-10", "11-20", "21-50", "51+"]
    )
    a = (
        s.groupby("events_in_session", observed=True)
        .agg(
            sessions=("missing", "size"),
            missing=("missing", "sum"),
            buying=("bought", "sum"),
            missing_and_buying=("missing", lambda m: int((m & s.loc[m.index, "bought"]).sum())),
        )
        .reset_index()
    )
    a["share_missing"] = a.missing / a.sessions
    save(a, "source_missing_by_events")
    b = (
        s.groupby("missing")
        .agg(
            sessions=("events", "size"),
            mean_events=("events", "mean"),
            median_events=("events", "median"),
            one_page=("page_views", lambda x: (x <= 1).mean()),
            new=("visitor", lambda x: (x == "new").mean()),
            gclid=("has_gclid", "mean"),
            product_view=("steps", lambda x: x.str.contains("V").mean()),
            basket=("steps", lambda x: x.str.contains("B").mean()),
            buying=("bought", "sum"),
        )
        .reset_index()
    )
    save(b, "source_missing_profile")
    month = s.day.str[:6]
    c = (
        s.groupby([month, "has_gclid"])
        .agg(sessions=("missing", "size"), share_missing=("missing", "mean"), buying=("bought", "sum"))
        .reset_index()
    )
    save(c, "source_missing_by_month_and_click_id")
    m = s.session_source.fillna("")
    own = m.str.contains("googlemerchandisestore")
    s["session_channel"] = np.select(
        [
            s.missing & s.has_gclid,
            s.missing,
            own,
            m.str.endswith("/ organic") & s.has_gclid,
            m.str.endswith("/ organic"),
            m.str.endswith("/ cpc"),
            m.str.endswith("/ referral"),
            m.str.endswith("(none)"),
        ],
        ["Missing, click ID", "Missing", "Own site", "Organic with click ID", "Organic search", "Paid search", "Referral", "Direct"],
        "Hidden or other",
    )
    e = s.groupby("session_channel").agg(sessions=("bought", "size"), buying=("bought", "sum"), revenue=("revenue", "sum")).reset_index()
    e["naive_rate"] = e.buying / e.sessions
    save(e, "source_session_channels")
    paid = s.has_gclid | (s.session_channel == "Paid search")
    f = pd.DataFrame(
        [
            {"definition": n, "sessions": int(k.sum()), "buying": int((k & s.bought).sum()), "rate": (k & s.bought).sum() / k.sum()}
            for n, k in (
                ("labelled cpc", s.session_channel == "Paid search"),
                ("labelled cpc or click ID key", paid),
                ("labelled organic", m.str.endswith("/ organic")),
                ("labelled organic without click ID key", m.str.endswith("/ organic") & ~s.has_gclid),
            )
        ]
    )
    save(f, "paid_search_definitions")


if __name__ == "__main__":
    channels()
    missing_source()
