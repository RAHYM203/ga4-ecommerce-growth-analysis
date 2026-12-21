"""Check every number in the test plan, README, memo and dashboard text against results/.

Usage: python tests/test_documents.py (or pytest).
Two rules for each document: every figure listed here must be in the text, and every number in the text must come from
a listed figure or from the fixed values of that document (dates, chosen levels, layout).
"""
import re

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
    out.append(f"| Weeks to detect a 5% lift, cautious traffic | {weeks('sign-in page')} | {weeks('information form')} | {weeks('product page')} |")
    out += [f"| Baseline | {pc(a.baseline)} (cautious), {pc(b.baseline)} (optimistic) |", f"+{pt(a.target_points)} points, a 7% relative lift", f"{n(a.per_group)} users per group", f"{a.weeks:.0f} full weeks", f"{b.weeks_for_planned_sample:.0f} full weeks for the same sample"]
    assert a.weeks == a.weeks_for_planned_sample
    out += [f"{usd(a.extra_revenue_per_week)} a week", f"{usd(b.extra_revenue_per_week)} at the average", f"{pc(sign.leavers / form.leavers - 1, 0)} more than the form", pc(1 - csv("checkout_page_rates").query("visitor == 'all' and from_page == 'sign-in page'").rate.iloc[0]), f"a {pc(0.1 * page.leavers / page.successes, 0)} lift"]
    s = csv("58_").query("page_before == 'basket'").set_index("page_after")
    lost = s.sessions - s.info_later
    pages = csv("56_")
    out += [f"In {n(s.sessions.sum())} sessions", f"{n(lost.sum())} of these never", f"{n(lost['(session ends)'])} ended", f"{n(lost['basket'])} went back", f"{n(lost['home'])} went to the home page", f"{n(s.sessions['registersuccess'])} of the {n(s.sessions.sum())} sessions",
            f"{n(pages[pages.basket_then_info & ~pages.basket_then_signin].sessions.sum())} sessions reached the form"]
    out += [f"{pc(late.same_day_share_of_successes)} to {pc(sign.same_day_share_of_successes)}", f"| Purchase rate | {pc(late.purchase_rate)} to {pc(sign.purchase_rate)} |", f"| Revenue per user | {usd(late.revenue_per_user, 2)} to {usd(sign.revenue_per_user, 2)} |", f"| Payment page rate | {pc(late.payment_rate)} to {pc(sign.payment_rate)} |"]
    out += [f"| {n(k.users_per_week)} | {pc(k.baseline)} | {n(k.per_group)} | {k.weeks:.0f} |" for k in (a, b)]
    sim = csv("test_simulation").set_index(["case", "truth", "rule"]).found
    look, peek = "one look at the end", "stop at the first significant of 12 looks"
    out += [f"{pc(sim['cautious', 'planned effect', look])} (cautious) and {pc(sim['optimistic', 'planned effect', look])} (optimistic)", f"false alarm in {pc(sim['cautious', 'no real effect', look])}", f"{pc(sim['optimistic', 'no real effect', look], 0)} to {pc(sim['optimistic', 'no real effect', peek], 0)}"]
    assert abs(sim["cautious", "no real effect", peek] - sim["optimistic", "no real effect", peek]) < 0.005
    m = csv("test_detectable_effect").set_index(["case", "weeks"])
    cell = lambda k, v: f"{pt(k[v + '_points'])} ({pc(k[v + '_lift'])})"
    for w in (2, 4, 6, 8, 12, 16, 24):
        x, y = m.loc["cautious", w], m.loc["optimistic", w]
        out.append(f"| {w} | {n(x.users_per_group)} | {cell(x, 'form')} | {cell(x, 'purchase')} | {n(y.users_per_group)} | {cell(y, 'form')} | {cell(y, 'purchase')} |")
    limit = m.loc["cautious", 12].form_points
    q = csv("test_scenario_check").set_index("scenario")
    out += [f"| {n(k.extra_checkouts)} | {pt(k.points_needed_at_signin)} points |" for _, k in q.iterrows()] + [f"the limit is {pt(limit)} points"]
    assert q.points_needed_at_signin["low"] < limit < q.points_needed_at_signin["base"]
    out += [f"keeping {pc(a.target_share_of_leavers)}", f"about {pt(a.expected_purchase_points)} points", f"{n(a.per_group_to_prove_purchases)} users per group", f"With {n(2 * a.per_group)} users", f"smaller group of {n(a.srm_smaller_group)}", f"±{pt(a.purchase_margin_of_error)} points", "450 purchases"]
    return out


def test_plan():
    fixed = "1 2 3 4 5 5% 7% 7 10 12 50 54 61 80 80% 95 95% 168 0 0.001 1.96 0.84 2% 10% 200,000"
    check("ab_test_plan.md", read("docs/ab_test_plan.md"), plan_figures(), fixed)


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
