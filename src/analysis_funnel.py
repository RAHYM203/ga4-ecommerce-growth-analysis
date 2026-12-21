"""Part A: session and user funnels, segments, standardised differences and rate/mix split. Part B: revenue opportunity."""

import numpy as np
import pandas as pd

from common import *

PAIRS = list(zip(STEPS[:-1], STEPS[1:])) + [("view", "purchase")]


def funnel_tables(s):
    columns, groups = {}, [("all", "all")]
    for dim in ("device", "channel", "visitor"):
        groups += [(dim, g) for g in sorted(s[dim].unique())]
    for dim, g in groups:
        mask = np.ones(len(s), bool) if dim == "all" else (s[dim] == g).to_numpy()
        columns[dim, g, "sessions"] = mask
        columns[dim, g, "buying"] = mask & s.bought.to_numpy()
        for step in STEPS:
            columns[dim, g, step] = mask & s[step].to_numpy()
    total, draws = user_bootstrap(s.user_key, columns)
    pairs = [("sessions", "view")] + PAIRS + [("sessions", "buying")]
    out = []
    for dim, g in groups:
        for a, b in pairs:
            low, high = interval(draws[dim, g, b] / draws[dim, g, a])
            out.append(
                {
                    "dimension": dim,
                    "group": g,
                    "from_step": a,
                    "to_step": b,
                    "from_sessions": int(total[dim, g, a]),
                    "to_sessions": int(total[dim, g, b]),
                    "rate": total[dim, g, b] / total[dim, g, a],
                    "low": low,
                    "high": high,
                }
            )
    save(pd.DataFrame(out), "funnel_rates")
    contrasts = [("device", "mobile", "desktop"), ("device", "tablet", "desktop"), ("visitor", "returning", "new")]
    contrasts += [("channel", c, "Organic search") for c in sorted(s.channel.unique()) if c != "Organic search"]
    out = []
    for dim, g, ref in contrasts:
        for a, b in pairs:
            est = total[dim, g, b] / total[dim, g, a] - total[dim, ref, b] / total[dim, ref, a]
            d = draws[dim, g, b] / draws[dim, g, a] - draws[dim, ref, b] / draws[dim, ref, a]
            low, high = interval(d)
            out.append(
                {
                    "dimension": dim,
                    "group": g,
                    "reference": ref,
                    "from_step": a,
                    "to_step": b,
                    "difference": est,
                    "low": low,
                    "high": high,
                    "p": p_value(est, d),
                }
            )
    out = pd.DataFrame(out)
    out["p_holm"] = holm(out.p)
    save(out, "funnel_differences")


def standardised_device(s):
    """Mobile minus desktop with the same channel and visitor mix (the mix of both devices together)."""
    s = s[s.device != "tablet"]
    out = []
    for name, base, goal in (
        ("view to cart", "view", "cart"),
        ("cart to checkout", "cart", "checkout"),
        ("checkout to payment", "checkout", "payment"),
        ("payment to purchase", "payment", "purchase"),
        ("all sessions to buying session", None, "bought"),
    ):
        part = s if base is None else s[s[base]]
        strata = part.channel + "|" + part.visitor
        names = sorted(strata.unique())
        columns = {}
        for d in ("mobile", "desktop"):
            for g in names:
                mask = ((part.device == d) & (strata == g)).to_numpy()
                columns[d, g, "n"], columns[d, g, "x"] = mask, mask & part[goal].to_numpy()
        total, draws = user_bootstrap(part.user_key, columns)

        def calc(t):
            n = {d: np.array([np.asarray(t[d, g, "n"], float) for g in names]) for d in ("mobile", "desktop")}
            x = {d: np.array([np.asarray(t[d, g, "x"], float) for g in names]) for d in ("mobile", "desktop")}
            weight = (n["mobile"] + n["desktop"]) / (n["mobile"] + n["desktop"]).sum(axis=0)
            rate = {d: np.divide(x[d], n[d], out=np.zeros_like(x[d]), where=n[d] > 0) for d in n}
            crude = x["mobile"].sum(axis=0) / n["mobile"].sum(axis=0) - x["desktop"].sum(axis=0) / n["desktop"].sum(axis=0)
            return crude, (weight * (rate["mobile"] - rate["desktop"])).sum(axis=0)

        crude, standard = calc(total)
        crude_d, standard_d = calc(draws)
        out.append(
            {
                "rate": name,
                "crude_difference": crude,
                "crude_low": interval(crude_d)[0],
                "crude_high": interval(crude_d)[1],
                "standardised_difference": standard,
                "low": interval(standard_d)[0],
                "high": interval(standard_d)[1],
            }
        )
    save(pd.DataFrame(out), "device_standardised")


def time_decomposition(s):
    """Change in buying-session rate after 24 December, split into rate and visitor-mix parts (Kitagawa)."""
    # Only labels that carry information: how often this browser came before, and whether it came from an ad click.
    strata = pd.cut(s.session_number, [0, 1, 2, 5, np.inf], labels=["1", "2", "3-5", "6+"]).astype(str) + "|" + s.has_gclid.astype(str)
    late = (s.day > "20201224").to_numpy()
    names, columns = sorted(strata.unique()), {}
    for g in names:
        mask = (strata == g).to_numpy()
        for t, when in ((0, ~late), (1, late)):
            columns[t, g, "n"], columns[t, g, "x"] = mask & when, mask & when & s.bought.to_numpy()
    total, draws = user_bootstrap(s.user_key, columns)

    def calc(t):
        n = [np.array([np.asarray(t[k, g, "n"], float) for g in names]) for k in (0, 1)]
        x = [np.array([np.asarray(t[k, g, "x"], float) for g in names]) for k in (0, 1)]
        share = [a / a.sum(axis=0) for a in n]
        rate = [np.divide(a, b, out=np.zeros_like(a), where=b > 0) for a, b in zip(x, n)]
        rates = ((share[0] + share[1]) / 2 * (rate[1] - rate[0])).sum(axis=0)
        mix = ((rate[0] + rate[1]) / 2 * (share[1] - share[0])).sum(axis=0)
        return x[0].sum(axis=0) / n[0].sum(axis=0), x[1].sum(axis=0) / n[1].sum(axis=0), rates + mix, rates, mix

    out = [
        {"part": k, "value": v, "low": interval(d)[0], "high": interval(d)[1]}
        for k, v, d in zip(
            ("rate 26 Nov to 24 Dec", "rate 25 Dec to 25 Jan", "change", "from rates inside groups", "from traffic mix"),
            calc(total),
            calc(draws),
        )
    ]
    save(pd.DataFrame(out), "time_decomposition")


def user_funnel(s):
    joined = s.sort_values(["user_key", "start_ts"]).groupby("user_key").steps.agg("".join).reset_index()
    joined = add_funnel(joined)
    same = add_funnel(s.copy()).groupby("user_key")[STEPS].any().sum()
    frame = pd.DataFrame(
        {
            "step": STEPS,
            "users_any_session_in_order": [int(joined[k].sum()) for k in STEPS],
            "users_within_one_session": [int(same[k]) for k in STEPS],
            "sessions": [int(s[k].sum()) for k in STEPS],
        }
    )
    for c in frame.columns[1:].tolist():
        frame["rate_" + c] = frame[c] / frame[c].shift()
    frame["all_users"] = s.user_key.nunique()
    save(frame, "funnel_users")


def category_funnel():
    p = clean(load("session_products"))
    p = p[p.day.between(*FUNNEL_WINDOW)]
    c = p.groupby(KEY + ["category"])[["viewed", "in_checkout", "bought"]].any().reset_index()
    c = c[c.viewed]
    names, columns = sorted(c.category.unique()), {}
    for g in names:
        m = (c.category == g).to_numpy()
        columns[g, "v"], columns[g, "k"], columns[g, "o"] = (
            m,
            m & c.in_checkout.to_numpy(),
            m & c.bought.to_numpy() & c.in_checkout.to_numpy(),
        )
    t, d = user_bootstrap(c.user_key, columns)
    out = []
    for g in names:
        r = {"category": g, "view_sessions": int(t[g, "v"]), "checkout_sessions": int(t[g, "k"]), "order_sessions": int(t[g, "o"])}
        for label, a, b in (("view_to_checkout", "v", "k"), ("checkout_to_order", "k", "o")):
            if t[g, a]:
                r[label] = t[g, b] / t[g, a]
                r[label + "_low"], r[label + "_high"] = interval(d[g, b] / d[g, a])
        out.append(r)
    save(pd.DataFrame(out), "funnel_categories")


def weekly_and_returns(s):
    """Inputs for the opportunity: how much step rates move from week to week, and how many leavers buy later anyway."""
    week = pd.to_datetime(s.day).dt.to_period("W").dt.start_time
    full = s[(week >= "2020-11-30") & (week <= "2021-01-18")].assign(week=week)
    w = full.groupby("week")[STEPS].sum()
    rates = pd.DataFrame({f"{a}_to_{b}": w[b] / w[a] for a, b in PAIRS}).reset_index()
    save(rates.assign(week=rates.week.dt.strftime("%Y-%m-%d")), "funnel_weekly_rates")
    orders = load("orders")
    orders = orders[orders.day <= REVENUE_WINDOW[1]].groupby("user_key").ts.max()
    last = s.user_key.map(orders)
    out = []
    for a, b in PAIRS[:-1]:
        left = s[a] & ~s[b]
        early = left & (s.day <= "20201226")
        out.append(
            {
                "from_step": a,
                "to_step": b,
                "leaving_sessions": int(left.sum()),
                "of_these_order_in_same_session": int((left & (s.orders > 0)).sum()),
                "order_later_in_window": int((left & (s.orders == 0) & (last > s.start_ts)).sum()),
                "leaving_until_26_dec": int(early.sum()),
                "with_order_same_or_later_until_26_dec": int((early & ((s.orders > 0) | (last > s.start_ts))).sum()),
            }
        )
    out = pd.DataFrame(out)
    out["share_buying_anyway"] = (out.of_these_order_in_same_session + out.order_later_in_window) / out.leaving_sessions
    out["share_buying_anyway_30_days_follow_up"] = out.with_order_same_or_later_until_26_dec / out.leaving_until_26_dec
    save(out, "funnel_leavers")


def opportunity(s):
    """Extra revenue in the observed window if one step rate rose by a relative lift. Every other rate stays as observed.

    extra buying sessions = sessions at the step x step rate x lift x later rate x (1 - share buying anyway) x quality
    revenue = extra buying sessions x revenue per buying session (blank purchases count as buying with no revenue)
    quality: recovered sessions are assumed to finish at only part of the usual later rate.
    Steps after the cart use every session that reached the cart, not only those that came through a product page.
    """
    s = s.copy()
    s = add_funnel(s, ["[AB]", "K", "P", "O"], "any_").rename(
        columns={"any_view": "c1", "any_cart": "c2", "any_checkout": "c3", "any_payment": "c4"}
    )
    last = s.user_key.map(load("orders").query("day <= @REVENUE_WINDOW[1]").groupby("user_key").ts.max()).astype(float).fillna(0)
    leaks = [
        ("product page to cart", "view", "cart", "purchase"),
        ("cart to checkout", "c1", "c2", "c4"),
        ("checkout to payment", "c2", "c3", "c4"),
        ("payment to purchase", "c3", "c4", "c4"),
    ]
    scenarios = {"low": (0.02, 0.25), "base": (0.05, 0.50), "high": (0.10, 0.75)}
    out = []
    for name, a, b, end in leaks:
        left = (s[a] & ~s[b]).to_numpy()
        anyway = left & ((s.orders > 0) | (last > s.start_ts)).to_numpy()
        columns = {"n": s[a], "x": s[b], "end": s[end], "left": left, "anyway": anyway, "revenue": s.revenue, "buying": s.bought}
        t, d = user_bootstrap(s.user_key, columns)

        def gain(v, lift, quality):
            return v["x"] * lift * v["end"] / v["x"] * (1 - v["anyway"] / v["left"]) * quality * v["revenue"] / v["buying"]

        row = {
            "leak": name,
            "sessions_at_step": int(t.n),
            "sessions_going_on": int(t.x),
            "step_rate": t.x / t.n,
            "leaving": int(t.left),
            "share_buying_anyway": t.anyway / t.left,
            "later_rate": t.end / t.x,
            "revenue_per_buying_session": t.revenue / t.buying,
        }
        for k, (lift, quality) in scenarios.items():
            row[k + "_revenue"] = gain(t, lift, quality)
        row["base_low"], row["base_high"] = interval(gain(d, *scenarios["base"]))
        p1 = row["step_rate"]
        p2 = p1 * 1.05
        row["sessions_per_group_for_5pct_lift"] = np.ceil((1.959964 + 0.841621) ** 2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p2 - p1) ** 2)
        january = s[s.day.between("20210104", "20210124")]
        row["sessions_per_week_4_to_24_jan"] = january[a].sum() / 3
        row["weeks_needed_two_groups"] = 2 * row["sessions_per_group_for_5pct_lift"] / row["sessions_per_week_4_to_24_jan"]
        out.append(row)
    save(pd.DataFrame(out), "opportunity")


def checkout_pages():
    """Rates between checkout pages from sql/56, for new and returning visitors. Sessions, simple 95% Wilson intervals."""
    d = pd.read_csv(RESULTS / "56_checkout_pages.csv")
    out = []
    for g in ("all", "new", "returning"):
        k = d if g == "all" else d[d.visitor == g]
        count = lambda *flags: int(k[np.logical_and.reduce([k[f] for f in flags])].sessions.sum())
        for a, b, n, x in (
            ("basket", "sign-in page", count("basket"), count("basket_then_signin")),
            ("basket", "your information", count("basket"), count("basket_then_info")),
            ("sign-in page", "your information", count("basket_then_signin"), count("signin_then_info")),
            ("your information", "payment", count("basket_then_info"), count("then_payment")),
            ("payment", "review", count("then_payment"), count("then_review")),
            ("review", "order completed", count("then_review"), count("then_completed")),
        ):
            p, z = x / n, 1.959964
            mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
            out.append(
                {
                    "visitor": g,
                    "from_page": a,
                    "to_page": b,
                    "from_sessions": n,
                    "to_sessions": x,
                    "rate": p,
                    "low": mid - half,
                    "high": mid + half,
                }
            )
    save(pd.DataFrame(out), "checkout_page_rates")


def scripted_effect():
    """The same main funnel with and without the scripted users."""
    out = []
    for name, keep in (("with scripted users", True), ("without scripted users", False)):
        k = add_funnel(sessions_with_context(FUNNEL_WINDOW, keep))
        out.append(
            {
                "version": name,
                "sessions": len(k),
                "buying_sessions": int(k.bought.sum()),
                **{x: int(k[x].sum()) for x in STEPS},
                **{f"{a}_to_{b}": k[b].sum() / k[a].sum() for a, b in PAIRS},
            }
        )
    k = sessions_with_context(REVENUE_WINDOW, True)
    m = k[k.user_key.isin(scripted_users())]
    save(pd.DataFrame(out), "scripted_effect")
    save(
        pd.DataFrame(
            [
                {
                    "users": m.user_key.nunique(),
                    "sessions": len(m),
                    "first_sessions": int((m.session_number == 1).sum()),
                    "sessions_with_checkout": int(m.steps.str.contains("K").sum()),
                    "sessions_with_payment": int(m.steps.str.contains("P").sum()),
                    "orders": int(m.orders.sum()),
                    "revenue": m.revenue.sum(),
                    "all_sessions_with_checkout_to_15_dec": int((k.steps.str.contains("K") & (k.day <= SCRIPT_END)).sum()),
                    "share_of_checkout_sessions_to_15_dec": (m.steps.str.contains("K") & (m.day <= SCRIPT_END)).sum()
                    / (k.steps.str.contains("K") & (k.day <= SCRIPT_END)).sum(),
                }
            ]
        ),
        "scripted_totals",
    )


if __name__ == "__main__":
    s = add_funnel(sessions_with_context(FUNNEL_WINDOW))
    funnel_tables(s)
    standardised_device(s)
    time_decomposition(s)
    user_funnel(s)
    category_funnel()
    weekly_and_returns(s)
    opportunity(s)
    checkout_pages()
    scripted_effect()
