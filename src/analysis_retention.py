"""Part D: weekly retention by first-visit week, repeat purchase and time to first purchase."""

import numpy as np
import pandas as pd

from common import *

END = pd.Timestamp("2021-01-31")
DAY = 86400000000


def main():
    s, users, orders = (clean(load(name)) for name in ("sessions", "users", "orders"))
    new = users[users.first_visit_day.notna()].copy()
    new["first"] = pd.to_datetime(new.first_visit_day)
    new["cohort"] = new["first"].dt.to_period("W").dt.start_time
    v = s[["user_key", "day"]].merge(new[["user_key", "first", "cohort"]], on="user_key")
    v["week"] = (pd.to_datetime(v.day) - v["first"]).dt.days // 7
    active = v[v.week >= 0].drop_duplicates(["user_key", "week"]).groupby(["cohort", "week"]).size()
    size = new.groupby("cohort").size()
    out = []
    for cohort, n in size.items():
        last_first_visit = min(cohort + pd.Timedelta(days=6), END)
        for week in range(1, 13):
            if last_first_visit + pd.Timedelta(days=7 * week + 6) <= END:
                x = int(active.get((cohort, week), 0))
                p, z = x / n, 1.959964
                centre, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
                out.append(
                    {
                        "cohort_week_start": cohort.strftime("%Y-%m-%d"),
                        "new_users": n,
                        "week": week,
                        "returned": x,
                        "retention": p,
                        "low": centre - half,
                        "high": centre + half,
                    }
                )
    r = pd.DataFrame(out)
    r.round(6).to_csv(RESULTS / "retention_weekly.csv", index=False, lineterminator="\n")
    print(r.pivot(index="cohort_week_start", columns="week", values="retention").round(4).to_string())
    save(
        r.groupby("week")
        .agg(cohorts=("new_users", "size"), new_users=("new_users", "sum"), returned=("returned", "sum"))
        .assign(retention=lambda d: d.returned / d.new_users)
        .reset_index(),
        "retention_pooled",
    )

    o = orders[orders.day <= REVENUE_WINDOW[1]].sort_values("ts")
    first = o.groupby("user_key").agg(first_ts=("ts", "first"), first_day=("day", "first"), first_revenue=("revenue", "first"))
    o = o.merge(first, left_on="user_key", right_index=True)
    o["gap"] = (o.ts - o.first_ts) / DAY
    follow = first[first.first_day <= "20201226"]
    later = o[o.user_key.isin(follow.index) & (o.gap > 0) & (o.gap <= 30)]
    other_day = later[later.day != later.first_day]
    rows = []
    for name, x in (
        ("another order within 30 days", later.user_key.nunique()),
        ("another order on another day within 30 days", other_day.user_key.nunique()),
    ):
        n = len(follow)
        p = x / n
        half = 1.959964 * np.sqrt(p * (1 - p) / n)
        rows.append({"measure": name, "buyers_with_30_days_follow_up": n, "buyers": x, "share": p, "low": p - half, "high": p + half})
    save(pd.DataFrame(rows), "repeat_purchase")

    b = first.merge(new[["user_key", "first", "first_visit_ts", "first_visit_day"]], left_index=True, right_on="user_key")
    b = b[b.first_visit_day <= "20201226"]
    b["days"] = (b.first_ts - b.first_visit_ts) / DAY
    b = b[(b.days >= 0) & (b.days <= 30)]
    row = {
        "buyers_first_seen_until_26_dec_buying_within_30_days": len(b),
        "same_session_or_day_share": (b.days < 1).mean(),
        "within_1_hour_share": (b.days < 1 / 24).mean(),
        "within_7_days_share": (b.days < 7).mean(),
        "after_7_days_share": (b.days >= 7).mean(),
        "median_hours": b.days.median() * 24,
        "p75_days": b.days.quantile(0.75),
        "p90_days": b.days.quantile(0.9),
    }
    save(pd.DataFrame([row]), "time_to_first_purchase")


if __name__ == "__main__":
    main()
