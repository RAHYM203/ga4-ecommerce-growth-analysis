"""Check the figures in docs/findings.md, and in problems 10 and 11 of docs/data_quality.md, against results/.

Usage: python tests/test_findings_doc.py (or pytest). Figures without a check are listed at the end.
"""

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def csv(name):
    return pd.read_csv(next((ROOT / "results").glob(name + "*.csv")), keep_default_na=False, na_values=[""])


def one(frame, **where):
    for k, v in where.items():
        frame = frame[frame[k] == v]
    assert len(frame) == 1, where
    return frame.iloc[0]


def n(v):
    return f"{v:,.0f}"


def pc(v, d=1):
    return f"{100 * v:.{d}f}%"


def pt(v, d=1):
    return f"{100 * v:.{d}f}"


def usd(v, d=0):
    return f"${v:,.{d}f}"


def script_claims():
    total, effect, days = csv("scripted_totals").iloc[0], csv("scripted_effect"), csv("54_")
    early, late = days[days.day <= 20201215], days[days.day > 20201215]
    assert early.cap_first_sessions.sum() == total.users and early.paths_over_80_steps.sum() > 400
    return [
        f"about {early.cap_first_sessions.mean():.0f} first sessions",
        f"about {late.cap_first_sessions.mean():.0f} a day",
        n(total.users),
        pc(total.share_of_checkout_sessions_to_15_dec),
        f"{total.orders:.0f} orders",
        usd(total.revenue),
        pc(effect.checkout_to_payment[0]),
        pc(effect.checkout_to_payment[1]),
    ]


def claims():
    r, diff, sql = csv("funnel_rates"), csv("funnel_differences"), csv("55_").set_index("visitor")
    ties = csv("69_").set_index("visitor")
    assert (ties.cart_strictly_later == sql.cart).all() and (ties.product_view == sql.product_view).all()
    a = lambda x, y, g="all", d="all": one(r, dimension=d, group=g, from_step=x, to_step=y)
    steps = [("sessions", "view"), ("view", "cart"), ("cart", "checkout"), ("checkout", "payment"), ("payment", "purchase")]
    for (x, y), column in zip(steps, ("product_view", "cart", "checkout", "payment", "purchase")):
        assert a(x, y).to_sessions == sql[column].sum()
    head = "Main funnel"
    hidden = csv("hidden_carts")
    assert (1 - hidden.view_to_cart > 1 - hidden.cart_to_checkout).all(), "the product page is still the largest loss"
    yield (
        head,
        [
            f"{pc(hidden.share[0])} of sessions with such an add",
            f"{pc(hidden.share[1])} of all sessions with an add",
            f"the {n(hidden.visits_with_basket_page_only[0])} sessions",
            f"{pc(hidden.view_to_cart.min())} to {pc(hidden.view_to_cart.max())} reached the cart",
            f"{pc(hidden.cart_to_checkout.min())} to {pc(hidden.cart_to_checkout.max())} of carts",
        ],
    )
    yield head, [n(a("sessions", "view").from_sessions), n(sql.all_purchase_sessions.sum())]
    yield head, [f"| {n(k.to_sessions)} | {pc(k.rate)} | {pc(k.low)} to {pc(k.high)} |" for k in (a(*s) for s in steps)]
    k, u = a("view", "purchase"), csv("funnel_users").set_index("step").users_any_session_in_order
    yield head, [f"{pc(k.rate)} ({pc(k.low)} to {pc(k.high)})", n(u["view"]), n(u["purchase"]), pc(u["purchase"] / u["view"])]
    seen, x = csv("62_"), csv("robustness").set_index("variant")
    lost = seen[~seen.view_recorded]
    assert (
        seen.sessions.sum() == x.product_views["product page address opened"]
        and seen.cart.sum() / seen.sessions.sum() - x.view_to_cart["product page address opened"] < 1e-6
    )
    yield head, [f"Another {n(lost.sessions.sum())} sessions", f"{n(one(lost, dino_page=True).sessions)} of them"]
    yield (
        head,
        [
            f"| {label} | {n(x.product_views[v])} | {pc(x.view_to_cart[v])} |"
            for label, v in (
                ("Recorded product view (main)", "main"),
                ("Recorded product view, without sessions on the Dino Game Tee page", "recorded view, without the Dino Game Tee page"),
                ("Every product page address opened", "product page address opened"),
                ("Every address, without sessions on the Dino Game Tee page", "product page address, without the Dino Game Tee page"),
            )
        ],
    )
    yield "1. Traffic that looks", script_claims()

    e = csv("rule_effect")
    w, x = e.iloc[0], e.iloc[1]
    yield (
        "1. Traffic that looks",
        [
            f"| {label} | {n(w[k])} | {n(x[k])} |"
            for label, k in (
                ("Sessions", "sessions"),
                ("Product view recorded", "view"),
                ("Buying sessions, any path", "buying_sessions"),
                ("Orders, 1 November to 25 January", "orders_86_days"),
            )
        ],
    )
    yield (
        "1. Traffic that looks",
        [
            f"| Revenue, 1 November to 25 January | {usd(w.revenue_86_days)} | {usd(x.revenue_86_days)} |",
            pc(1 - x.revenue_86_days / w.revenue_86_days),
        ],
    )
    yield (
        "1. Traffic that looks",
        [
            f"| {label} | {n(w[b])} ({pc(w[f'{a}_to_{b}'])}) | {n(x[b])} ({pc(x[f'{a}_to_{b}'])}) |"
            for label, a, b in (
                ("Reached the cart", "view", "cart"),
                ("Began checkout", "cart", "checkout"),
                ("Entered payment", "checkout", "payment"),
                ("Bought", "payment", "purchase"),
            )
        ],
    )
    yield (
        "1. Traffic that looks",
        [
            f"{n(w.checkout - w.payment)} checkouts stop",
            f"{n(x.checkout - x.payment)} without it",
            f"so {pc(1 - (x.checkout - x.payment) / (w.checkout - w.payment), 0)} of them",
            f"{pc(1 - x.checkout_to_payment)} of checkouts",
        ],
    )
    cost = csv("rule_cost")
    normal = [n(v) for v in cost.normal_first_sessions]
    yield (
        "1. Traffic that looks",
        [
            f"{normal[0]}, {normal[1]} and {normal[2]} of the 2,378",
            f"{pc(cost.share_of_removed.min(), 0)} to {pc(cost.share_of_removed.max(), 0)}",
        ],
    )

    two, o, p = "2. Most visits", csv("opportunity").set_index("leak"), csv("checkout_page_rates")
    yield two, [pc(1 - a("view", "cart").rate), pc(1 - a("cart", "checkout").rate)]
    sign = {g: one(p, visitor=g, from_page="sign-in page", to_page="your information") for g in ("all", "new", "returning")}
    yield two, [n(sign["all"].from_sessions)] + [pc(1 - s.rate) for s in sign.values()]
    signin, pages = csv("58_").query("page_before == 'basket'"), csv("56_")
    yield (
        two,
        [
            f"In {n(signin.sessions.sum())} sessions",
            pc(1 - signin.info_later.sum() / signin.sessions.sum()),
            n(pages[pages.basket_then_info & ~pages.basket_then_signin].sessions.sum()) + " sessions",
        ],
    )
    for leak, k in o.iterrows():
        yield (
            two,
            [
                f"| {leak[0].upper() + leak[1:]} | {n(k.sessions_at_step)} | {usd(k.low_revenue)} | {usd(k.base_revenue)} | {usd(k.high_revenue)} | {usd(k.base_low)} to {usd(k.base_high)} |"
            ],
        )
        for name, lift, quality in (("low", 0.02, 0.25), ("base", 0.05, 0.5), ("high", 0.1, 0.75)):
            again = (
                k.sessions_at_step
                * k.step_rate
                * lift
                * k.later_rate
                * (1 - k.share_buying_anyway)
                * quality
                * k.revenue_per_buying_session
            )
            assert abs(again - k[name + "_revenue"]) < 1
    yield two, [usd(o.revenue_per_buying_session.iloc[0], 2), f"{pc(o.share_buying_anyway.min())} and {pc(o.share_buying_anyway.max())}"]
    weekly = csv("funnel_weekly_rates").drop(columns="week")
    assert ((weekly.pct_change().iloc[1:, :4].abs() > 0.05).mean().mean()) > 0.5

    three = "3. New visitors"
    new, ret = a("view", "purchase", "new", "visitor"), a("view", "purchase", "returning", "visitor")
    yield (
        three,
        [
            f"{pc(new.rate)} ({n(new.to_sessions)} of {n(new.from_sessions)} sessions)",
            f"{pc(ret.rate)} ({n(ret.to_sessions)} of {n(ret.from_sessions)})",
        ],
    )
    for x, y in (("view", "purchase"), ("checkout", "payment")):
        k = one(diff, dimension="visitor", from_step=x, to_step=y)
        assert k.p_holm < 0.001
        yield three, [f"{pt(k.difference)} points ({pt(k.low)} to {pt(k.high)}"]
    assert (diff[diff.dimension == "visitor"].p_holm < 0.05).all()
    yield three, [pc(a("checkout", "payment", g, "visitor").rate) for g in ("new", "returning")]
    yield (
        three,
        [pc(sql.sessions["returning"] / sql.sessions.sum()), pc(sql.all_purchase_sessions["returning"] / sql.all_purchase_sessions.sum())],
    )

    four, t = "4. The buying rate", csv("time_decomposition")
    yield (
        four,
        [
            pc(t.value[0], 2),
            pc(t.value[1], 2),
            f"{pt(t.value[2], 2)} points ({pt(t.low[2], 2)} to {pt(t.high[2], 2)})",
            f"{pt(t.value[3], 2)} points",
            f"{pt(t.value[4], 2)} points",
        ],
    )
    assert t.value[4] / t.value[2] < 0.25

    daily = csv("60_")
    daily = daily[~daily.scripted]
    rate = lambda a, b, digits=1: (lambda k: pc(k.buying_sessions.sum() / k.sessions.sum(), digits))(daily[daily.day.between(a, b)])
    yield (
        four,
        [
            f"{rate(20201126, 20201217, 2)} from 26 November to 17 December and {rate(20201218, 20201224, 2)} from 18 to 24 December",
            f"{rate(20201207, 20201213)} from 7 December, {rate(20210104, 20210110)} from 4 January and {rate(20210118, 20210124)} from 18 January",
        ],
    )

    five, c = "5. Channel, device", csv("channels")
    main = c[c.rule == "channel"]
    for _, k in main.iterrows():
        yield (
            five,
            [
                f"| {k.channel} | {n(k.users)} | {pc(k.conversion, 2)} ({pc(k.conversion_low, 2)} to {pc(k.conversion_high, 2)}) | {usd(k.revenue_per_user, 2)} ({usd(k.revenue_per_user_low, 2)} to {usd(k.revenue_per_user_high, 2)}) | {usd(k.average_order, 2)} | {pc(k.revenue_share)} |"
            ],
        )
    cd = csv("channel_differences")
    assert (cd[(cd.rule == "channel") & (cd.channel != "Unattributable")].p_holm > 0.05).all()
    assert (diff[(diff.dimension == "device")].p_holm > 0.05).all()
    label, click, lang = (
        csv("label_checks").set_index("check"),
        csv("label_channel_click_id").set_index("value"),
        csv("label_country_language").set_index("country"),
    )
    paid = f"{pc(click.share_with_click_id['Paid search'], 2)} against {pc(click.share_without_click_id['Paid search'], 2)}"
    language_p = f"p = {label.p['country against browser language, users']:.2f}"
    raw = csv("53_").query("pair == 'country and language'")
    zh = lambda c: f"{n(raw[(raw.a == c) & (raw.b == 'zh')].users.sum())} of {n(lang.users[c])}"
    size = lambda k: f"p = {label.p[k]:.2f}, V = {label.cramers_v[k]:.3f}"  # tests over the full tables
    with_id, without_id = click.sessions_with_click_id, click.sessions_without_click_id
    yield (
        five,
        [
            f"{pc(click.share_with_click_id['Paid search'], 2)} are labelled paid search, against {pc(click.share_without_click_id['Paid search'], 2)}",
            f"{n(with_id['Paid search'])} of {n(with_id.sum())} against {n(without_id['Paid search'])} of {n(without_id.sum())}",
        ],
    )
    yield (
        five,
        [
            f"{pc(lang.zh['China'])} for China, {pc(lang.zh['Germany'])} for Germany, {pc(lang.zh['United States'])} for the United States",
            f"{zh('China')}, {zh('Germany')} and {zh('United States')}",
        ],
    )
    yield (
        five,
        [size("channel against click ID key, first sessions"), size("country against browser language, users")]
        + [size(f"{k}: scripted against other first sessions") for k in ("country", "channel", "device")],
    )
    yield (
        five,
        [
            f"{n(csv('scripted_totals').users[0])} against {n(label.rows['device: scripted against other first sessions'] - csv('scripted_totals').users[0])} first sessions"
        ],
    )

    seen = csv("66_").query("label == 'channel'").set_index(["value", "has_first_visit"])
    for v in ("Organic search", "Direct", "Referral", "Paid search", "Unattributable"):
        x, y = seen.loc[(v, False)], seen.loc[(v, True)]
        yield five, [f"| {v} | {pc(x.users / (x.users + y.users))} | {pc(x.buyers / x.users)} | {pc(y.buyers / y.users, 2)} |"]
    p3 = [label.p[f"{k} against first_visit event, users"] for k in ("channel", "device", "country")]
    assert p3[0] < 0.001
    system = csv("53_").query("pair == 'device and system' and b == 'Windows'").set_index("a").users
    yield (
        five,
        [
            f"V = {label.cramers_v['channel against first_visit event, users']:.3f})",
            f"p = {p3[1]:.2f} and p = {p3[2]:.2f}",
            f"{system['mobile']} users are labelled mobile",
            f"{n(system['desktop'])} desktop",
        ],
    )
    new_rate = lambda v: pc(seen.buyers[v, True] / seen.users[v, True], 2)
    yield five, [f"it is {new_rate('Unattributable')} against {new_rate('Organic search')}"]
    before = lambda v: pc(seen.users[v, False] / seen.users[v].sum())
    yield "11. Channel, country", [f"{before('Unattributable')} of Unattributable", f"against {before('Organic search')} of organic"]
    p = csv("checkout_page_rates").query("visitor == 'all'").set_index("from_page").rate
    yield (
        "Smaller problems",
        [
            f"{pc(p['payment'])} of payment",
            f"but {pc(o.set_index('leak').step_rate['payment to purchase'] if 'leak' in o else o.step_rate['payment to purchase'])} buy",
        ],
    )

    other, m, f = (
        "Other results",
        csv("source_missing_by_events").set_index("events_in_session"),
        csv("paid_search_definitions").set_index("definition"),
    )
    yield (
        other,
        [
            pc(m.share_missing["3"]),
            pc(m.share_missing["51+"]),
            pc(f.rate["labelled cpc"], 2),
            pc(f.rate["labelled cpc or click ID key"], 2),
            n(f.sessions["labelled cpc"]),
            n(f.sessions["labelled cpc or click ID key"]),
        ],
    )
    ret = csv("retention_pooled").set_index("week").retention
    weekly = csv("retention_weekly").query("cohort_week_start >= '2020-11-02'").set_index(["week", "cohort_week_start"])
    share = lambda k: f"{pc(k.retention)} ({pc(k.low)} to {pc(k.high)})"
    first, fourth = weekly.loc[1], weekly.loc[4]
    assert first.loc["2020-11-09":"2020-11-30"].low.min() > first.loc["2020-12-07":].high.max()
    yield (
        "6. Few new users",
        [pc(ret[1], 2), pc(ret[4], 2)]
        + [
            f"| {n(k.new_users)} | {share(k)} | {share(fourth.loc[day]) if day in fourth.index else 'not yet observed'} |"
            for day, k in first.iterrows()
        ],
    )
    rep, time = (
        csv("repeat_purchase").iloc[1],
        csv("time_to_first_purchase").iloc[0],
    )
    yield (
        other,
        [
            pc(rep.share),
            f"{pc(rep.low)} to {pc(rep.high)}",
            n(rep.buyers_with_30_days_follow_up),
            pc(time.same_session_or_day_share),
            pc(time.after_7_days_share),
        ],
    )
    v, b = csv("items_view_to_checkout"), csv("items_checkout_to_order")
    k = csv("65_").set_index(["events_in_session", "has_gclid"])
    rate = lambda g: pc(g.buying_sessions.sum() / g.sessions.sum(), 2)
    ad, rest = k.xs(True, level=1), k.xs(False, level=1)
    assert k.loc["1 to 10"].buying_sessions.sum() == 0
    yield (
        other,
        [
            f"buy at {rate(ad)}, the others at {rate(rest)}",
            f"{pc(ad.sessions['1 to 10'] / ad.sessions.sum())} of them",
            f"against {pc(rest.sessions['1 to 10'] / rest.sessions.sum())} of",
            f"{pc(ad.buying_sessions['31 to 100'] / ad.sessions['31 to 100'])} and {pc(rest.buying_sessions['31 to 100'] / rest.sessions['31 to 100'])}",
        ],
    )
    slow, pack, shell, bottle = (
        one(v, product="Google Cotopaxi Shell"),
        one(v, product="Google Utility BackPack"),
        one(b, product="Google Cotopaxi Shell"),
        one(b, product="Android Buoy Bottle"),
    )
    assert slow.q < 0.001 and v.viewed.min() >= 200
    yield (
        other,
        [
            f"{n(slow.viewed)} users opened",
            f"{slow.viewed_checkout} of them",
            f"{pc(slow.rate)} against {pc(slow.category_rate)} for apparel",
        ],
    )
    tee = one(csv("items_landing_page"), product="Google Dino Game Tee")
    yield other, [f"{n(tee.viewed)} users opened", f"only {n(tee.recorded)} have"]
    yield (
        other,
        [f"{pack.viewed_checkout} of {n(pack.viewed)} ({pc(pack.rate)} against {pc(pack.category_rate)} for bags, q = {pack.q:.3f}"],
    )
    for k in (shell, bottle):
        yield other, [f"{k.checkout_bought} of {k.checkout}", f"{pc(k.rate)} against {pc(k.category_rate)}", f"q = {k.q:.3f}"]
    assert one(v, product="Google Black Tee").checkout == 0

    robust, x = "Robustness", csv("robustness").set_index("variant")
    clean = x.drop("scripted users kept")
    span = lambda col, d=1: (x[col].min(), x[col].max())
    assert (
        len(x) == 13
        and (x.view_to_cart < 0.5).all()
        and (x.cart_to_checkout < x[["checkout_to_payment", "payment_to_purchase"]].min(axis=1)).all()
    )
    assert (x.returning_minus_new_view_to_purchase_low > 0).all() and (x.late_minus_early_buying_rate_high < 0).all()
    yield (
        robust,
        [
            f"{pc(span('view_to_cart')[0])} to {pc(x.view_to_cart.max())}",
            f"{pc(x.cart_to_checkout.min())} to {pc(x.cart_to_checkout.max())}",
        ],
    )
    yield (
        robust,
        [
            f"{pt(x.returning_minus_new_view_to_purchase.min())} to {pt(x.returning_minus_new_view_to_purchase.max())} points",
            f"{pt(x.late_minus_early_buying_rate.min(), 2)} to {pt(x.late_minus_early_buying_rate.max(), 2)} points",
        ],
    )
    yield (
        robust,
        [
            pc(x.checkout_to_payment["scripted users kept"]),
            f"{pc(clean.checkout_to_payment.min())} to {pc(clean.checkout_to_payment.max())}",
        ],
    )
    unknown = c[c.channel == "Unattributable"].set_index("rule").conversion
    yield robust, [pc(unknown["channel"], 2), pc(unknown["channel_alt"], 2)]
    referral = cd[(cd.channel == "Referral") & (cd.metric == "conversion")].set_index("rule").p_holm
    assert referral["channel_alt"] < 0.05 < referral["channel"]

    hours, totals = csv("label_hours").iloc[0], csv("scripted_totals").iloc[0]
    yield "10. Traffic that looks", script_claims() + [n(totals.sessions)]
    extra = csv("64_").iloc[0]
    yield (
        "4. Some orders",
        [
            f"{extra.similar_orders:.0f} orders",
            f"({pc(extra.similar_orders / extra.orders)}, {usd(extra.similar_revenue)} or {pc(extra.similar_revenue / extra.revenue)} of revenue, {extra.similar_users:.0f} users)",
            f"{n(extra.orders - extra.similar_orders)} orders",
            usd((extra.revenue - extra.similar_revenue) / (extra.orders - extra.similar_orders), 2),
        ],
    )
    c23 = (
        csv("23_").query("month == 'total' or month == 'all'") if csv("23_").month.astype(str).isin(["total", "all"]).any() else csv("23_")
    )
    yield (
        "5. The session source",
        [f"only {n(c23.gclid_and_cpc.sum())} of these", f"so {n(c23.with_cpc_medium.sum() - c23.gclid_and_cpc.sum())} of them"],
    )
    z = csv("62_").set_index(["view_recorded", "dino_page"])
    d, o6, v0 = z.loc[(False, True)], z.loc[(False, False)], z.loc[(True, False)]
    yield (
        "12. Many product",
        [
            f"{n(z.sessions.sum())} sessions",
            f"only {n(z.sessions[True].sum())} have",
            f"{n(z.sessions[False].sum())} have none",
            f"{n(d.sessions)} of the",
            f"{n(d.landed_on_product_page)} of these",
            f"{n(d.opened_nothing_else)} opened",
            f"about {d.average_engagement_events:.0f} engagement",
            f"against {v0.average_engagement_events:.0f} in",
            f"The other {n(o6.sessions)}",
            f"{pc(o6.cart / o6.sessions)} of them",
            f"against {pc(v0.cart / v0.sessions)}",
        ],
    )
    y = csv("robustness").set_index("variant").view_to_cart
    yield "12. Many product", [f"{pc(y['product page address opened'])} to {pc(y['recorded view, without the Dino Game Tee page'])}"]
    path = csv("68_").set_index(["kind", "path_length"])
    rule, long, other = (
        path.loc["rule"].sum(),
        path.loc[("rule", "more than 80 steps")],
        path.loc[("other first sessions with checkout", "more than 80 steps")],
    )
    assert rule.sessions == csv("scripted_totals").users[0]
    yield (
        "1. Traffic that looks",
        [
            f"| Under the rule, all | {n(rule.sessions)} | {rule.different_paths} | {n(rule.shared)} ({pc(rule.shared / rule.sessions)}) | {rule.with_payment} |"
        ],
    )
    yield (
        "1. Traffic that looks",
        [
            f"| Under the rule, more than 80 steps | {n(long.sessions)} | {long.different_paths} | {long.shared} ({pc(long.shared / long.sessions)}) | {long.with_payment} |"
        ],
    )
    yield (
        "1. Traffic that looks",
        [
            f"more than 80 steps | {other.sessions} | {other.different_paths} | {other.shared} | {other.with_payment} |",
            f"appears {long.most_common_path} times",
            f"{rule.different_paths} different paths do not",
        ],
    )
    yield "10. Traffic that looks", [f"There are {rule.different_paths} different"]
    main, any_cart = (
        csv("robustness").set_index("variant").loc["main"],
        csv("robustness").set_index("variant").loc["cart at any time in the session"],
    )
    more = round((any_cart.view_to_cart - main.view_to_cart) * main.product_views)
    yield (
        "2. Most visits",
        [
            f"{n(more)} more sessions reached it: {pc(any_cart.view_to_cart)} instead of {pc(main.view_to_cart)}, so {pc(1 - any_cart.view_to_cart)} did not"
        ],
    )
    allcarts = csv("opportunity").set_index("leak").loc["cart to checkout"]
    yield (
        "2. Most visits",
        [
            f"Of the {n(csv('rule_effect').cart[1])} that went on",
            f"Of all {n(allcarts.sessions_at_step)} sessions with a cart",
            f"{pc(1 - allcarts.step_rate)} did not begin",
        ],
    )
    yield "Robustness", [f"{pc(allcarts.step_rate)} for all sessions"]
    ps = [f"{label.p[f'{k}: scripted against other first sessions']:.2f}" for k in ("device", "country", "channel")]
    yield (
        "11. Channel, country",
        [paid, language_p, f"p = {ps[0]}, {ps[1]} and {ps[2]}", f"{pc(hours.lowest_hour_share, 2)} and {pc(hours.highest_hour_share, 2)}"],
    )


def test_findings_match_results():
    text = "\n".join((ROOT / "docs" / f).read_text(encoding="utf-8") for f in ("findings.md", "data_quality.md"))
    parts = re.split(r"^#+ ", text, flags=re.M)
    wrong, count, covered = [], 0, {}
    for title, figures in claims():
        body = next(p for p in parts if p.startswith(title))
        for figure in figures:
            count += 1
            covered.setdefault(title, []).append(figure)
            if not re.search(r"(?<![\d,.])" + re.escape(figure) + r"(?!\d|,\d|\.\d)", body):
                wrong.append((title, figure))
    for title, figures in covered.items():
        body = re.sub(r"\[[^\]]*\]\([^)]*\)", "", next(p for p in parts if p.startswith(title)))
        known = set(re.findall(r"\d[\d,.]*\d|\d", " ".join(figures)))
        print(f"{title}: no check for {[x for x in re.findall(r'\d[\d,.]*\d|\d', body) if x not in known]}")
    assert not wrong, "\n".join(map(str, wrong))
    print(f"{count} figures match the saved results.")


if __name__ == "__main__":
    test_findings_match_results()
