"""Check every number in the test plan, README, memo and dashboard text against results/.

Usage: python tests/test_documents.py (or pytest).
Two rules for each document: every figure listed here must be in the text, and every number in the text must come from
a listed figure or from the fixed values of that document (dates, chosen levels, layout).
The dashboard numbers are made in the browser, so they are read from the page itself if Chrome or Edge is installed.
"""

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from test_findings_doc import ROOT, csv, n, pc, pt, usd

NUMBER = re.compile(r"\d[\d,.]*\d|\d")


def plain(text):
    """Text without links, code, dates and list numbers."""
    text = re.sub(r"<!--.*?-->|```.*?```", " ", text, flags=re.S)
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"^\s*\d+\. ", " ", text, flags=re.M)
    text = re.sub(r"\[\d\d\]", " ", text)
    return re.sub(r"\b\d{1,2}( to \d{1,2})? (November|December|January)( \d{4})?", " ", text)


def check(name, text, figures, fixed):
    text = plain(text)
    missing = [f for f in figures if not re.search(r"(?<![\d,.])" + re.escape(f) + r"(?!\d|,\d|\.\d)", text)]
    known = set(NUMBER.findall(" ".join(figures))) | set(fixed.split())
    unknown = sorted(set(NUMBER.findall(text)) - known)
    assert not missing, f"{name}: not in the text: {missing}"
    assert not unknown, f"{name}: numbers without a source: {unknown}"
    print(f"ok   {name}: {len(figures)} figures match, no number without a source")


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def plan_figures():
    c = csv("test_candidates").set_index(["candidate", "period"])
    sign, form, page = (c.loc[k, "full"] for k in ("sign-in page", "information form", "product page"))
    late = c.loc["sign-in page", "late"]
    d = csv("test_design").set_index("case")
    a, b = d.loc["cautious"], d.loc["optimistic"]
    out = []

    def row(label, f):
        out.append(f"| {label} | " + " | ".join(f(k) for k in (sign, form, page)) + " |")

    row("Eligible users", lambda k: n(k.users))
    row("Success rate", lambda k: pc(k.baseline))
    row("Users who leave", lambda k: n(k.leavers))
    row("Users who buy", lambda k: pc(k.purchase_rate))
    row("Extra revenue if the success rate rises by 5% of itself", lambda k: usd(k.revenue_if_5pct_lift))
    row("Leavers who must stay for that", lambda k: pc(k.leavers_to_keep_for_5pct_lift))
    row("Extra revenue if 1 in 10 leavers stay", lambda k: usd(k["revenue_if_1_in_10_leavers_stay"]))
    weeks = lambda k: str(int(-(-c.loc[k, "late"]["weeks_5%"] // 1)))
    out.append(
        f"| Weeks to detect a 5% lift, cautious traffic | {weeks('sign-in page')} | {weeks('information form')} | {weeks('product page')} |"
    )
    out += [
        f"| Baseline | {pc(a.baseline)} (cautious), {pc(b.baseline)} (optimistic) |",
        f"+{pt(a.target_points)} points, a 7% relative lift",
        f"{n(a.per_group)} users per group",
        f"{a.weeks:.0f} full weeks",
        f"{b.weeks_for_planned_sample:.0f} full weeks for the same sample",
        f"{a.weeks + 2:.0f} weeks",
    ]
    assert a.weeks == a.weeks_for_planned_sample
    out += [
        f"{usd(a.extra_revenue_per_week)} a week",
        f"{usd(b.extra_revenue_per_week)} with the average",
        f"{pc(sign.leavers / form.leavers - 1, 0)} more than at the form",
        f"{n(sign.leavers)}, which",
        f"a {pc(0.1 * page.leavers / page.successes, 0)} lift",
    ]
    s = csv("58_").query("page_before == 'basket'").set_index("page_after")
    lost = s.sessions - s.info_later
    pages = csv("56_")
    out += [
        f"In {n(s.sessions.sum())} sessions",
        f"{n(lost.sum())} of these did not",
        f"{n(lost['(session ends)'])} ended",
        f"{n(lost['basket'])} went back",
        f"{n(lost['home'])} went to the home page",
        f"Another {n(lost['registersuccess'])} saw",
        f"at most {usd(0.8 * 13 * a.extra_revenue_per_week)} times",
        f"{usd(0.8 * 13 * b.extra_revenue_per_week)} with optimistic",
        f"{n(s.sessions['registersuccess'])} of the {n(s.sessions.sum())} sessions",
        f"{n(pages[pages.basket_then_info & ~pages.basket_then_signin].sessions.sum())} sessions reached the form",
    ]
    out += [
        f"{pc(late.same_day_share_of_successes)} to {pc(sign.same_day_share_of_successes)}",
        f"| Purchase rate | {pc(late.purchase_rate)} to {pc(sign.purchase_rate)} |",
        f"| Revenue per user | {usd(late.revenue_per_user, 2)} to {usd(sign.revenue_per_user, 2)} |",
        f"| Payment page rate | {pc(late.payment_rate)} to {pc(sign.payment_rate)} |",
    ]
    out += [f"| {n(k.users_per_week)} | {pc(k.baseline)} | {n(k.per_group)} | {k.weeks:.0f} |" for k in (a, b)]
    sim = csv("test_simulation").set_index(["case", "truth", "rule"]).found
    look, peek = "one look at the end", "stop at the first significant of 12 looks"
    out += [
        f"{pc(sim['cautious', 'planned effect', look])} (cautious) and {pc(sim['optimistic', 'planned effect', look])} (optimistic)",
        f"false alarm in {pc(sim['cautious', 'no real effect', look])}",
        f"{pc(sim['optimistic', 'no real effect', look], 0)} to {pc(sim['optimistic', 'no real effect', peek], 0)}",
    ]
    assert abs(sim["cautious", "no real effect", peek] - sim["optimistic", "no real effect", peek]) < 0.005
    m = csv("test_detectable_effect").set_index(["case", "weeks"])
    cell = lambda k, v: f"{pt(k[v + '_points'])} ({pc(k[v + '_lift'])})"
    for w in (2, 4, 6, 8, 12, 16, 24):
        x, y = m.loc["cautious", w], m.loc["optimistic", w]
        out.append(
            f"| {w} | {n(x.users_per_group)} | {cell(x, 'form')} | {cell(x, 'purchase')} | {n(y.users_per_group)} | {cell(y, 'form')} | {cell(y, 'purchase')} |"
        )
    limit = m.loc["cautious", 12].form_points
    q = csv("test_scenario_check").set_index("scenario")
    out += [f"| {n(k.extra_checkouts)} | {pt(k.points_needed_at_signin)} points |" for _, k in q.iterrows()] + [
        f"the limit is {pt(limit)} points"
    ]
    assert q.points_needed_at_signin["low"] < limit < q.points_needed_at_signin["base"]
    out += [
        f"keeping {pc(a.target_share_of_leavers)}",
        f"about {pt(a.expected_purchase_points)} points",
        f"{n(a.per_group_to_prove_purchases)} users per group",
        f"With {n(2 * a.per_group)} users",
        f"smaller group of {n(a.srm_smaller_group)}",
        "450 purchases",
    ]
    v = csv("63_").set_index("visitor").loc["new"]
    out += [
        f"{n(v.straight_to_form)} of the {n(v.sessions)} first-ever",
        f"Only {v.straight_to_form_with_register_page} of the",
        f"{n(v.straight_to_form_and_bought)} bought",
        quarter(a, b),
    ]
    g = csv("test_gain_range").set_index(["case", "lift"])
    for lift in (0.02, 0.05):
        x, y = g.loc[("cautious", lift)], g.loc[("optimistic", lift)]
        out.append(f"| {pc(lift, 0)} | {usd(x.per_week)} | {usd(x.three_months)} | {usd(y.per_week)} |")
    x, y = g.loc[("cautious", 0.07)], g.loc[("optimistic", 0.07)]
    out.append(
        f"| 7% | {usd(x.per_week)} ({usd(x.per_week_low)} to {usd(x.per_week_high)}) | {usd(x.three_months)} | {usd(y.per_week)} ({usd(y.per_week_low)} to {usd(y.per_week_high)}) |"
    )
    e = csv("test_ordinary_signins").set_index("rate_from")
    low, high, total = e.loc["other"], e.loc["home"], s.sessions.sum()
    out += [
        f"{pc(high.signin_per_page_view)} of home page views and {pc(low.signin_per_page_view)} of other",
        f"{n(low.ordinary_signins)} to {n(high.ordinary_signins)} of the {n(total)} basket cases ({pc(low.ordinary_signins / total, 0)} to {pc(high.ordinary_signins / total, 0)})",
        f"{pc(low.share_of_lost, 0)} to {pc(high.share_of_lost, 0)} of the {n(lost.sum())} lost",
        f"{pc(low.form_rate_without_them)} to {pc(high.form_rate_without_them)} of sessions reach the form instead of {pc(low.form_rate_all)}",
    ]
    out += [
        f"{pc(form.purchase_rate)} buy within 7 days, against {pc(sign.purchase_rate)} at the sign-in page",
        f"{usd(page.revenue_if_1_in_10_leavers_stay)} in 54 days, against {usd(sign.revenue_if_1_in_10_leavers_stay)}",
    ]
    k = csv("test_first_choice").query("case == 'cautious'").set_index(["candidate", "assumption"])
    for assumption in ("7% lift", "1 in 10 leavers stay"):
        x, y = k.loc[("sign-in page", assumption)], k.loc[("information form", assumption)]
        out += [f"Gain a week | {usd(x.gain_per_week)} | {usd(y.gain_per_week)} |", f"Weeks to detect it | {x.weeks:.0f} | {y.weeks:.0f} |"]
        out.append(
            f"Leavers who must stay | {pc(x.share_of_leavers)} | {pc(y.share_of_leavers)} |"
            if assumption == "7% lift"
            else f"Lift this needs | {pc(x.lift)} | {pc(y.lift)} |"
        )
    k = csv("test_limits").set_index(["candidate", "case", "limit_points"])
    out.append(
        f"| Safety limit of 3.5 points | Weeks | {k.weeks['sign-in page', 'cautious', 0.035]:.0f} | {k.weeks['information form', 'cautious', 0.035]:.0f} |"
    )
    for points, label in (
        (0.01, "1 point"),
        (0.02, "2 points"),
        (0.025, "2.5 points"),
        (0.03, "3 points"),
        (0.035, "3.5 points"),
        (0.05, "5 points"),
    ):
        x, y = k.loc[("sign-in page", "cautious", points)], k.loc[("sign-in page", "optimistic", points)]
        out.append(f"| {label} | {usd(x.loss_per_week_at_limit)} | {n(x.per_group)} | {x.weeks:.0f} | {y.weeks:.0f} |")
    out.append(
        f"{k.weeks['sign-in page', 'cautious', 0.035]:.0f} weeks against {k.weeks['information form', 'cautious', 0.035]:.0f}, because"
    )
    e = csv("test_expected_value").set_index("case").loc["cautious"]
    out += [
        f"other 80% bring {usd(e.three_months_80_percent)} in",
        f"rollout in {pc(e.chance_of_rollout, 0)} of cases",
        f"about {usd(e.expected_value)} of sales",
    ]
    out += safety_figures()
    return out


def quarter(a, b):
    return f"{usd(13 * a.extra_revenue_per_week)} to {usd(13 * b.extra_revenue_per_week)}"


def safety_figures():
    k = csv("test_safety_rule").set_index(["case", "true_effect"])
    a, b = k.loc["cautious"], k.loc["optimistic"]
    out = [
        f"in {pc(a.two_sided_3_blocked['no effect'], 0)} of the tests (cautious) or {pc(b.two_sided_3_blocked['no effect'], 0)} (optimistic)"
    ]
    for label, truth in (
        ("None", "no effect"),
        ("Rise as expected (about 1 point)", "expected gain"),
        ("Fall of 2 points", "fall of 2 points"),
        ("Fall of 3.5 points", "fall at the limit"),
    ):
        out.append(
            f"| {label} | "
            + " | ".join(pc(t[rule][truth], 0) for t in (a, b) for rule in ("two_sided_3_blocked", "one_sided_3_5_blocked"))
            + " |"
        )
    for label, truth in (
        ("None", "no effect"),
        ("Rise as expected (about 1 point)", "expected gain"),
        ("Fall of 2 points", "fall of 2 points"),
        ("Fall of 3.5 points", "fall at the limit"),
    ):
        out.append(f"| {label} | {pc(a.all_rules_rollout[truth], 0)} | {pc(b.all_rules_rollout[truth], 0)} |")
    out.append(f"to a rollout in {pc(a.all_rules_rollout['fall of 2 points'], 0)}")
    first = a.loc["no effect"]
    assert (
        round(first.margin_for_80_percent, 3) == 0.035
        and (k.two_sided_3_blocked - k.two_sided_3_blocked_formula).abs().max() < 0.005
        and (k.one_sided_3_5_blocked - k.one_sided_3_5_blocked_formula).abs().max() < 0.005
    )
    return out + [
        f"in {pc(1 - a.one_sided_3_5_blocked['fall of 2 points'], 0)} of the tests (cautious)",
        f"about {usd(first.revenue_per_week_at_limit)} a week",
        f"would need {-(-first.weeks_for_break_even // 1):.0f} weeks",
        f"from {pt(first.one_sided_error_at_end)} to {pt(first.one_sided_error_after_holdout)} points",
    ]


def test_plan():
    fixed = "1 2 2.5 3 3.5 4 5 6 7 8 10 11 12 13 24% 20 50 54 61 20% 80 95 168 13 0 0.001 1.96 0.84 200,000"
    check("ab_test_plan.md", read("docs/ab_test_plan.md"), plan_figures(), fixed)


def shared():
    """Figures that several documents use."""
    r = csv("funnel_rates").query("dimension == 'all'").set_index(["from_step", "to_step"])
    d, e, s, o = csv("test_design").set_index("case"), csv("rule_effect"), csv("58_").query("page_before == 'basket'"), csv("opportunity")
    v = csv("funnel_rates").query("dimension == 'visitor' and from_step == 'view' and to_step == 'purchase'").set_index("group").rate
    return r, d.loc["cautious"], d.loc["optimistic"], e.iloc[0], e.iloc[1], n(s.sessions.sum()), n((s.sessions - s.info_later).sum()), o, v


def test_memo():
    r, a, b, raw, clean, signin, lost, o, _ = shared()
    text = read("docs/executive_memo.md")
    value, pick = (
        csv("test_expected_value").set_index("case").loc["cautious"],
        csv("test_first_choice").query("case == 'cautious' and assumption == '7% lift'").set_index("candidate").share_of_leavers,
    )
    figures = [
        f"Of {n(clean['view'])} visits",
        f"{n(clean.cart)} went on to the cart",
        f"{n(clean.purchase)} to a purchase",
        f"In {signin} visits",
        f"{lost} of these did not",
        f"{pc(1 - raw.checkout_to_payment, 0)} of checkouts",
        f"without it, {pc(1 - clean.checkout_to_payment, 0)}",
        f"at most {usd(value.three_months_80_percent)} times",
        f"only {pc(value.chance_of_rollout, 0)} of tests",
        f"about {usd(value.expected_value)}",
        f"keeping {pc(pick['information form'], 0)} of its leavers, not {pc(pick['sign-in page'], 0)}",
        f"{usd(a.extra_revenue_per_week)} more sales a week",
        f"{usd(b.extra_revenue_per_week)} with the average",
        f"almost {usd(csv('test_safety_rule').revenue_per_week_at_limit[0])} a week",
        f"takes {a.weeks + 2:.0f} weeks",
    ]
    figures.append(
        f"from {pc(csv('test_candidates').query("candidate == 'sign-in page' and period == 'late'").purchase_rate.iloc[0])} to {pc(csv('test_safety_rule').purchase_rate[0] - 0.035)}"
    )
    check("executive_memo.md", text, figures, "4 5 1 7 7%")
    words = len(re.sub(r"[#*]", "", text).split())
    assert words <= 350, f"The memo has {words} words"


def test_readme():
    r, a, b, raw, clean, signin, lost, o, v = shared()
    carts, who = (
        o.set_index("leak").loc["cart to checkout"],
        csv("test_candidates").query("period == 'full'").set_index("candidate").purchase_rate,
    )
    pick = csv("test_first_choice").query("case == 'cautious' and assumption == '7% lift'").set_index("candidate")
    form, sign, value = pick.loc["information form"], pick.loc["sign-in page"], csv("test_expected_value").set_index("case").loc["cautious"]
    limit = csv("test_limits").set_index(["candidate", "case", "limit_points"]).loc[("sign-in page", "cautious", 0.025)]
    anytime = csv("robustness").set_index("variant").view_to_cart["cart at any time in the session"]
    who_late = csv("test_safety_rule").purchase_rate[0]
    sql, t, click, cost = (
        csv("55_").set_index("visitor"),
        csv("time_decomposition").value,
        csv("label_channel_click_id").set_index("value").loc["Paid search"],
        csv("rule_cost").normal_first_sessions,
    )
    events = csv("10_session_ids").iloc[0]
    log = csv("query_log").drop_duplicates("sql_file", keep="last")
    log = log[log.sql_file.str.match(r"\d\d_")].bytes.sum() / 1e9  # the project's own files, without one-off checks
    figures = [
        f"of {n(clean['view'])} visits",
        f"{pc(clean.view_to_cart)} went on to the cart",
        f"{pc(clean.view_to_purchase)} ended",
        f"{pc(v['new'])} finish, against {pc(v['returning'])} of",
        f"{usd(a.extra_revenue_per_week)} to {usd(b.extra_revenue_per_week)} a week",
        f"{n(clean['view'])} visits had a recorded product view, {n(clean.cart)} reached the cart, {n(clean.checkout)} began checkout, {n(clean.payment)} entered payment and {n(clean.purchase)} bought",
        f"{pc(1 - raw.checkout_to_payment)} of checkouts",
        f"without it, {pc(1 - clean.checkout_to_payment)}",
        f"{n(csv('62_').sessions.sum())} opened",
        f"For {n(csv('62_').query('not view_recorded').sessions.sum())} of these",
        f"{pc(csv('62_').cart.sum() / csv('62_').sessions.sum())} went on",
        f"({usd(raw.revenue_86_days)} against {usd(clean.revenue_86_days)}",
        f"{pc(1 - clean.view_to_cart)} of visits with a recorded",
        f"visits that went on, {pc(1 - clean.cart_to_checkout)} did not",
        f"Of all {n(carts.sessions_at_step)} cart visits",
        f"{pc(1 - carts.step_rate)} did not",
        f"({pc(who['information form'])} against {pc(who['sign-in page'])})",
        f"({usd(form.gain_per_week)} against {usd(sign.gain_per_week)} a week)",
        f"keep {pc(form.share_of_leavers)} of the people who leave there, against {pc(sign.share_of_leavers)}",
        f"it is {pc(1 - anytime)}",
        f"less than {usd(value.three_months_80_percent)} times",
        f"bring {usd(value.three_months_80_percent)} of sales",
        f"rollout in {pc(value.chance_of_rollout, 0)} of cases",
        f"about {usd(value.expected_value)}",
        f"{limit.weeks:.0f} weeks for {usd(limit.loss_per_week_at_limit)}",
        f"({form.weeks:.0f} weeks against {sign.weeks:.0f})",
        f"about {100 * who_late:.0f} buy today",
        f"fall to about {100 * who_late - 3.5:.0f}",
        "{:.0f} weeks against {:.0f}".format(
            *csv("test_limits")
            .query("case == 'cautious' and limit_points == 0.035")
            .set_index("candidate")
            .weeks[["information form", "sign-in page"]]
        ),
        f"up to {usd(csv('test_safety_rule').revenue_per_week_at_limit[0])} a week",
        f"{pc(sql.all_purchase_sessions['returning'] / sql.all_purchase_sessions.sum())} of the visits that buy",
        f"{pc(t[0], 2)} of visits",
        f"{pc(t[1], 2)} afterwards",
        f"({pc(click.share_with_click_id, 2)} against {pc(click.share_without_click_id, 2)})",
        f"from {pc(a.baseline)} to {pc(a.target_rate)}",
        f"{n(a.per_group)} users per group",
        f"{a.weeks + 2:.0f} weeks with",
        f"{a.weeks:.0f} weeks of test",
        f"{n(cost.min())} to {n(cost.max())} normal visitors out of {n(csv('scripted_totals').users[0])}",
        f"{n(events.events)} events",
        f"{n(events.users)} users",
        f"about {log:.0f} GB",
        f"{n(clean.sessions)} visits",
    ]
    check("README.md", read("README.md"), figures, "4 7 7% 1 5 12 13 100 2,000 3.12 3.14 00 31 40 47 50 68")


def find_browser():
    places = [shutil.which(k) for k in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge")] + [
        "C:/Program Files/Google/Chrome/Application/chrome.exe",
        "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    return next((p for p in places if p and Path(p).exists()), None)


def test_dashboard():
    script = read("docs/dashboard_data.js")
    saved = json.loads(script[script.index("{") : script.index(";\nwindow.SQL")])
    for name, text in saved.items():
        assert text == (ROOT / "results" / f"{name}.csv").read_text(encoding="utf-8"), f"dashboard_data.js is not up to date: {name}"
    static = re.sub(r"<head>.*?</head>|<option.*?</option>|<[^>]+>", " ", read("docs/index.html"), flags=re.S)
    path, events = shared()[4], csv("10_session_ids").iloc[0].events
    assert 0.7 < 1 - path.view_to_cart < 0.8, "the headline says three in four"
    figures = [
        f"Of {n(path['view'])} visits with a recorded product view, {n(path['view'] - path.cart)} did not go on to the cart",
        f"{n(events)} recorded events",
    ]
    check("index.html, fixed text", re.sub(r"\s+", " ", static), figures, "4 61 1 95 2 5 8 12 2,000")
    browser = find_browser()
    if not browser:
        print("skip index.html, numbers in the page: no Chrome or Edge found")
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        page = subprocess.run(
            [
                browser,
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                f"--user-data-dir={profile}",
                "--dump-dom",
                (ROOT / "docs" / "index.html").as_uri(),
            ],
            capture_output=True,
            timeout=120,
        ).stdout.decode("utf-8")
    text = re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<[^>]+>", " ", page, flags=re.S))
    r, a, b, raw, clean, signin, lost, o, _ = shared()
    c = csv("channels").query("rule == 'channel'")
    k = csv("retention_weekly").query("week <= 6 and cohort_week_start >= '2020-11-02'")
    figures = [
        n(clean.sessions),
        n(clean.buying_sessions),
        pc(clean.buying_rate, 2),
        n(clean.orders_61_days),
        usd(clean.revenue_61_days),
        usd(clean.revenue_61_days / clean.orders_61_days, 2),
    ]
    figures += [n(clean[x]) for x in ("view", "cart", "checkout", "payment", "purchase")] + [
        pc(v[x]) for v in (raw, clean) for x in ("view_to_cart", "cart_to_checkout", "checkout_to_payment", "payment_to_purchase")
    ]
    figures += [
        usd(raw.revenue_61_days),
        n(csv("62_").query("not view_recorded").sessions.sum()),
        n(o.set_index("leak").sessions_going_on["cart to checkout"]),
        signin,
        lost,
        n(a.per_group),
        pc(a.baseline),
        pc(a.target_rate),
        usd(a.extra_revenue_per_week),
        usd(b.extra_revenue_per_week),
        usd(0.8 * 13 * a.extra_revenue_per_week),
        usd(csv("test_expected_value").expected_value[0]),
        usd(csv("test_safety_rule").revenue_per_week_at_limit[0]),
    ]
    figures += (
        [pc(x) for x in csv("test_candidates").query("period == 'full' and candidate != 'product page'").purchase_rate]
        + [
            usd(x)
            for x in csv("test_limits")
            .query("candidate == 'sign-in page' and case == 'cautious' and 0.02 <= limit_points <= 0.035")
            .loss_per_week_at_limit
        ]
        + [n(x) for x in csv("63_").query("visitor == 'new'")[["straight_to_form", "sessions"]].iloc[0]]
    )
    figures += [pc(x, 2) for x in c.conversion] + [pc(x) for x in k.retention] + [n(x) for x in k.new_users.unique()]
    missing = [f for f in figures if f not in text]
    assert not missing, f"not on the page: {missing}"
    print(f"ok   index.html, numbers in the page: {len(figures)} figures match")


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
