"""Part F: do the main results hold under other reasonable choices? One row per variant."""

import numpy as np
import pandas as pd

from common import *


def measure(name, s, letters=MAIN):
    s = add_funnel(s.copy(), letters)
    new, late = (s.visitor == "new").to_numpy(), (s.day > "20201224").to_numpy()
    columns = {k: s[k] for k in STEPS}
    columns.update({"n": np.ones(len(s)), "buy": s.bought})
    for tag, mask in (("new", new), ("ret", ~new)):
        columns.update({f"{k}_{tag}": s[k].to_numpy() & mask for k in STEPS})
        columns.update({f"n_{tag}": mask, f"buy_{tag}": s.bought.to_numpy() & mask})
    for tag, mask in (("early", ~late), ("late", late)):
        columns.update({f"n_{tag}": mask, f"buy_{tag}": s.bought.to_numpy() & mask})
    t, d = user_bootstrap(s.user_key, columns, reps=1000)
    rate = lambda v, a, b: v[b] / v[a]
    row = {"variant": name, "sessions": len(s), "product_views": int(t["view"]), "buying_sessions": int(t.buy)}
    metrics = {
        "view_to_cart": lambda v: rate(v, "view", "cart"),
        "cart_to_checkout": lambda v: rate(v, "cart", "checkout"),
        "checkout_to_payment": lambda v: rate(v, "checkout", "payment"),
        "payment_to_purchase": lambda v: rate(v, "payment", "purchase"),
        "returning_minus_new_view_to_purchase": lambda v: rate(v, "view_ret", "purchase_ret") - rate(v, "view_new", "purchase_new"),
        "returning_minus_new_checkout_to_payment": lambda v: (
            rate(v, "checkout_ret", "payment_ret") - rate(v, "checkout_new", "payment_new")
        ),
        "returning_minus_new_buying_rate": lambda v: rate(v, "n_ret", "buy_ret") - rate(v, "n_new", "buy_new"),
        "late_minus_early_buying_rate": lambda v: rate(v, "n_late", "buy_late") - rate(v, "n_early", "buy_early"),
    }
    for k, f in metrics.items():
        row[k] = f(t)
        row[k + "_low"], row[k + "_high"] = interval(f(d))
    return row


def view_first(s):
    """Move the product view to the start of the session, so that a cart before the view counts too."""
    s = s.copy()
    s["steps"] = np.where(s.steps.str.contains("V"), "V" + s.steps, s.steps)
    return s


def main():
    s = sessions_with_context(FUNNEL_WINDOW)
    dino = opened_dino_page(s)
    full = sessions_with_context(REVENUE_WINDOW)
    day = (
        s.sort_values(["user_key", "start_ts"])
        .groupby(["user_key", "day"])
        .agg(steps=("steps", "".join), visitor=("visitor", "first"), bought=("bought", "any"))
        .reset_index()
    )
    rows = [
        measure("main", s),
        measure("scripted users kept", sessions_with_context(FUNNEL_WINDOW, True)),
        measure("product page address opened", s, ["[VW]"] + MAIN[1:]),
        measure("product page address, without the Dino Game Tee page", s[~dino], ["[VW]"] + MAIN[1:]),
        measure("recorded view, without the Dino Game Tee page", s[~dino]),
        measure("any product or list view", s, ["[VLW]"] + MAIN[1:]),
        measure("add_to_cart only", s, ["V", "A", "K", "P", "O"]),
        measure("one session per user and day", day),
        measure("basket page only, from 1 November", full, ["V", "B", "K", "P", "O"]),
        measure("without 26 to 30 November", s[s.day > "20201130"]),
        measure("without unattributable users", s[s.channel != "Unattributable"]),
        measure("without click ID sessions", s[~s.has_gclid]),
        measure("cart at any time in the session", view_first(s)),
    ]
    frame = pd.DataFrame(rows)
    frame.round(6).to_csv(RESULTS / "robustness.csv", index=False, lineterminator="\n")
    for k in [c for c in frame.columns if c + "_low" in frame]:
        print(f"\n{k}\n" + frame[["variant", k, k + "_low", k + "_high"]].round(4).to_string())


if __name__ == "__main__":
    main()
