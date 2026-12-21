"""Numbers for docs/ab_test_plan.md: candidates, sample size, detectable effect by week, simulation. Reads only results/, needs no BigQuery.

Unit: user (browser). Two equal groups, two-sided 5%, 80% power. A lift is relative to the baseline rate.
Cautious case: traffic and baseline from 25 December to 18 January. Optimistic case: 26 November to 18 January.
"""
import numpy as np
import pandas as pd
from scipy import stats

from common import RESULTS, SEED, save

Z = stats.norm.ppf(0.975) + stats.norm.ppf(0.8)
CASES = {"cautious": "late", "optimistic": "full"}
CHOSEN, TARGET, QUALITY = "sign-in page", 0.07, 0.5
WEEKS = [2, 4, 6, 8, 10, 12, 16, 24]


def sample_size(p, lift):
    q = p * (1 + lift)
    return int(np.ceil(Z ** 2 * (p * (1 - p) + q * (1 - q)) / (q - p) ** 2))


def detectable(p, n):
    """Smallest rise in points that n users per group can detect. Solved step by step because the variance depends on the new rate."""
    d = 0.02
    for _ in range(100):
        q = min(p + d, 0.999)
        d = Z * np.sqrt((p * (1 - p) + q * (1 - q)) / n)
    return d


def candidates(d):
    out = []
    for (name, period), g in d.groupby(["candidate", "period"]):
        t = g.sum(numeric_only=True)
        days, users = g.days.iloc[0], t.users
        p, later, value = t.successes / users, t.buyers_with_success / t.successes, t.revenue / t.buyers
        mean = t.revenue / users
        row = {"candidate": name, "period": period, "days": days, "users": users, "users_per_week": users * 7 / days, "successes": t.successes, "baseline": p, "leavers": users - t.successes,
               "same_day_share_of_successes": t.successes_1_day / t.successes, "payment_rate": t.reached_payment / users, "purchase_rate": t.buyers / users, "buy_after_success": later, "revenue_per_buyer": value,
               "revenue_per_user": mean, "revenue_sd": np.sqrt(t.revenue_squares / users - mean ** 2)}
        # Extra revenue in the observed period; users won back finish at half the usual later rate (base case of docs/findings.md).
        row["revenue_if_5pct_lift"] = t.successes * 0.05 * later * QUALITY * value
        row["revenue_if_1_in_10_leavers_stay"] = row["leavers"] * 0.1 * later * QUALITY * value
        row["leavers_to_keep_for_5pct_lift"] = t.successes * 0.05 / row["leavers"]
        for lift in (0.05, TARGET, 0.1):
            n = sample_size(p, lift)
            row[f"per_group_{lift:.0%}"], row[f"weeks_{lift:.0%}"] = n, 2 * n / row["users_per_week"]
        row["detectable_points_12_weeks"] = detectable(p, row["users_per_week"] * 6)
        row["detectable_lift_12_weeks"] = row["detectable_points_12_weeks"] / p
        out.append(row)
    return pd.DataFrame(out)


def mde_table(c):
    out = []
    for case, period in CASES.items():
        r = c.loc[CHOSEN, period]
        for w in WEEKS:
            n = r.users_per_week * w / 2
            row = {"case": case, "weeks": w, "users_per_group": int(n)}
            for metric, p in (("form", r.baseline), ("payment", r.payment_rate), ("purchase", r.purchase_rate)):
                row[metric + "_points"] = detectable(p, n)
                row[metric + "_lift"] = row[metric + "_points"] / p
            row["revenue_per_user"] = Z * r.revenue_sd * np.sqrt(2 / n)
            row["revenue_per_user_lift"] = row["revenue_per_user"] / r.revenue_per_user
            out.append(row)
    return pd.DataFrame(out)


def design(c):
    """The chosen test, and what the revenue scenario of docs/findings.md asks of this one page."""
    leak = pd.read_csv(RESULTS / "opportunity.csv").set_index("leak").loc["cart to checkout"]
    context = pd.read_csv(RESULTS / "58_signin_context.csv").query("page_before == 'basket'")
    sessions, reached = context.sessions.sum(), context.info_later.sum()
    out = []
    for case, period in CASES.items():
        r = c.loc[CHOSEN, period]
        n = sample_size(r.baseline, TARGET)
        extra = r.successes * TARGET * r.buy_after_success * QUALITY
        weeks = int(np.ceil(2 * n / r.users_per_week))
        users = r.users_per_week * weeks / 2
        out.append({"case": case, "baseline": r.baseline, "target_rate": r.baseline * (1 + TARGET), "target_points": r.baseline * TARGET, "target_share_of_leavers": r.baseline * TARGET / (1 - r.baseline), "per_group": n,
                    "users_per_week": r.users_per_week, "weeks": weeks, "weeks_with_follow_up": weeks + 1, "expected_purchase_points": extra / r.users, "purchase_margin_of_error": 1.959964 * np.sqrt(2 * r.purchase_rate * (1 - r.purchase_rate) / users),
                    "extra_revenue_in_period": extra * r.revenue_per_buyer, "extra_revenue_per_week": extra * r.revenue_per_buyer * 7 / r.days, "per_group_to_prove_purchases": sample_size(r.purchase_rate, extra / r.users / r.purchase_rate)})
    out = pd.DataFrame(out)
    total = 2 * out.per_group.max()  # the test is planned with the larger, cautious sample
    out["weeks_for_planned_sample"] = np.ceil(total / out.users_per_week).astype(int)
    out["srm_smaller_group"] = np.floor((total - stats.norm.isf(0.0005) * np.sqrt(total)) / 2).astype(int)  # p < 0.001 from here down
    save(out, "test_design")
    rows = []
    for name, lift in (("low", 0.02), ("base", 0.05), ("high", 0.1)):
        points = leak.sessions_going_on * lift / sessions
        rows.append({"scenario": name, "cart_step_lift": lift, "extra_checkouts": leak.sessions_going_on * lift, "signin_sessions": sessions, "signin_rate": reached / sessions, "points_needed_at_signin": points, "lift_needed_at_signin": points / (reached / sessions)})
    save(pd.DataFrame(rows), "test_scenario_check")
    return out


def simulate(plan, runs=200_000, looks=12):
    """Check the formula: draw two groups many times and count how often the z-test (pooled) finds a difference."""
    rng, out = np.random.default_rng(SEED), []

    def rejects(a, b, n):
        pool = (a + b) / (2 * n)
        return np.abs(a - b) / n > stats.norm.ppf(0.975) * np.sqrt(2 * pool * (1 - pool) / n)

    for r in plan.itertuples():
        n = r.per_group
        for name, rate in (("no real effect", r.baseline), ("planned effect", r.target_rate)):
            out.append({"case": r.case, "truth": name, "per_group": n, "rule": "one look at the end", "found": rejects(rng.binomial(n, r.baseline, runs), rng.binomial(n, rate, runs), n).mean()})
        step = n // looks
        a, b = (rng.binomial(step, r.baseline, (runs // 4, looks)).cumsum(axis=1) for _ in range(2))
        out.append({"case": r.case, "truth": "no real effect", "per_group": n, "rule": f"stop at the first significant of {looks} looks", "found": rejects(a, b, step * np.arange(1, looks + 1)).any(axis=1).mean()})
    save(pd.DataFrame(out), "test_simulation")


if __name__ == "__main__":
    c = candidates(pd.read_csv(RESULTS / "59_test_candidates.csv"))
    save(c, "test_candidates")
    c = c.set_index(["candidate", "period"])
    save(mde_table(c), "test_detectable_effect")
    simulate(design(c))
