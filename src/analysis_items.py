"""Part E: products with many page views but few checkouts, and many checkouts but few orders.

One row per user and product, so repeated sessions of a user count once. Rates are shrunk towards the
category average with a beta prior fitted by the method of moments, and p-values use Benjamini-Hochberg.
"""
import numpy as np
import pandas as pd
from scipy import stats

from common import *


def rank(frame, n, x, minimum, name):
    d = frame[frame[n] >= minimum].copy()
    d["rate"] = d[x] / d[n]
    out = []
    for category, g in d.groupby("category"):
        mean = g[x].sum() / g[n].sum()
        spread = max(np.average((g.rate - mean) ** 2, weights=g[n]) - mean * (1 - mean) * len(g) / g[n].sum(), 1e-6)
        strength = max(mean * (1 - mean) / spread - 1, 1)
        a, b = mean * strength + g[x], (1 - mean) * strength + g[n] - g[x]
        g = g.assign(category_rate=mean, products_in_category=len(g), shrunk=a / (a + b), low=stats.beta.ppf(0.025, a, b), high=stats.beta.ppf(0.975, a, b))
        rest_n, rest_x = g[n].sum() - g[n], g[x].sum() - g[x]
        g["p"] = [stats.fisher_exact([[xi, ni - xi], [rx, rn - rx]])[1] if rn else 1.0 for xi, ni, rx, rn in zip(g[x], g[n], rest_x, rest_n)]
        out.append(g)
    d = pd.concat(out)
    d["q"] = benjamini_hochberg(d.p)
    d["missing_events"] = (d.category_rate - d.shrunk) * d[n]
    d = d.sort_values("missing_events", ascending=False)
    d.drop(columns=["rate_x"], errors="ignore").round(6).to_csv(RESULTS / f"{name}.csv", index=False, lineterminator="\n")
    low = d[(d.high < d.category_rate) & (d.q < 0.05)]
    print(f"\n== {name}: {len(d)} products, {len(low)} clearly low, {((d.low > d.category_rate) & (d.q < 0.05)).sum()} clearly high\n{low.head(14).round(4).to_string()}")


def main():
    p = clean(load("session_products"))
    p = p[p.day.between(*FUNNEL_WINDOW)]
    u = p.groupby(["user_key", "product", "category"]).agg(viewed=("viewed", "any"), quick=("quick_added", "any"), checkout=("in_checkout", "any"), bought=("bought", "any"), revenue=("revenue", "sum")).reset_index()
    u["viewed_checkout"], u["checkout_bought"] = u.viewed & u.checkout, u.checkout & u.bought
    g = u.groupby(["product", "category"])[["viewed", "quick", "checkout", "bought", "viewed_checkout", "checkout_bought", "revenue"]].sum().reset_index().astype({"revenue": float})
    never = g[(g.category == "Unknown")]
    listed = g[g.category != "Unknown"]
    save(pd.DataFrame([{"group": "in the item data", "products": len(listed), "viewing_users": listed.viewed.sum(), "users_reaching_checkout_with_it": listed.viewed_checkout.sum()},
                       {"group": "page views only, never listed or sold", "products": len(never), "viewing_users": never.viewed.sum(), "users_reaching_checkout_with_it": never.viewed_checkout.sum()}]), "items_never_listed")
    never.sort_values("viewed", ascending=False)[["product", "viewed"]].head(25).to_csv(RESULTS / "items_never_listed_top.csv", index=False, lineterminator="\n")
    print(never.sort_values("viewed", ascending=False)[["product", "viewed"]].head(12).to_string())
    rank(listed, "viewed", "viewed_checkout", 200, "items_view_to_checkout")
    rank(listed, "checkout", "checkout_bought", 50, "items_checkout_to_order")


if __name__ == "__main__":
    main()
