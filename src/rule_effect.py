"""Headline numbers with and without the scripted-traffic rule, and how many normal visitors the rule probably removes. Reads only results/."""

import pandas as pd

from common import FUNNEL_WINDOW, RESULTS, STEPS, save

COLUMNS = dict(zip(["product_view", "cart", "checkout", "payment", "purchase"], STEPS))


def effect(d):
    out = []
    for name, part in (("with the traffic", d), ("without the traffic", d[~d.scripted])):
        f = part[part.day.between(*map(int, FUNNEL_WINDOW))].rename(columns=COLUMNS).sum(numeric_only=True)
        t = part.sum(numeric_only=True)
        out.append(
            {
                "version": name,
                "sessions": f.sessions,
                **{s: f[s] for s in STEPS},
                "buying_sessions": f.buying_sessions,
                **{f"{a}_to_{b}": f[b] / f[a] for a, b in zip(STEPS, STEPS[1:])},
                "view_to_purchase": f.purchase / f["view"],
                "buying_rate": f.buying_sessions / f.sessions,
                "orders_61_days": f.orders,
                "revenue_61_days": f.revenue,
                "sessions_86_days": t.sessions,
                "orders_86_days": t.orders,
                "revenue_86_days": t.revenue,
                "average_order_86_days": t.revenue / t.orders,
            }
        )
    save(pd.DataFrame(out), "rule_effect")


def cost(d):
    """Three estimates of normal first sessions among the removed ones, from the same page after the pattern stopped."""
    early, late = d.loc["to 15 December"], d.loc["after 15 December"]
    out = [
        ("same number a day as afterwards", late.cap_first_sessions / late.days * early.days),
        (
            "same share of first sessions with a product page view",
            late.cap_first_sessions / late.all_first_sessions_with_product_view * early.all_first_sessions_with_product_view,
        ),
        ("same share without checkout as afterwards", early.without_checkout / (late.without_checkout / late.cap_first_sessions)),
    ]
    save(
        pd.DataFrame([{"estimate": k, "normal_first_sessions": v, "share_of_removed": v / early.cap_first_sessions} for k, v in out]),
        "rule_cost",
    )


if __name__ == "__main__":
    effect(pd.read_csv(RESULTS / "60_daily_funnel.csv"))
    cost(pd.read_csv(RESULTS / "61_rule_cost.csv").set_index("period"))
