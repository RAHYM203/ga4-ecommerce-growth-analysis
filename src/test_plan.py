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
    return int(np.ceil(Z**2 * (p * (1 - p) + q * (1 - q)) / (q - p) ** 2))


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
        row = {
            "candidate": name,
            "period": period,
            "days": days,
            "users": users,
            "users_per_week": users * 7 / days,
            "successes": t.successes,
            "baseline": p,
            "leavers": users - t.successes,
            "same_day_share_of_successes": t.successes_1_day / t.successes,
            "payment_rate": t.reached_payment / users,
            "purchase_rate": t.buyers / users,
            "buy_after_success": later,
            "revenue_per_buyer": value,
            "revenue_per_user": mean,
            "revenue_sd": np.sqrt(t.revenue_squares / users - mean**2),
        }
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
        out.append(
            {
                "case": case,
                "baseline": r.baseline,
                "target_rate": r.baseline * (1 + TARGET),
                "target_points": r.baseline * TARGET,
                "target_share_of_leavers": r.baseline * TARGET / (1 - r.baseline),
                "per_group": n,
                "users_per_week": r.users_per_week,
                "weeks": weeks,
                "weeks_with_follow_up": weeks + 1,
                "expected_purchase_points": extra / r.users,
                "purchase_margin_of_error": 1.959964 * np.sqrt(2 * r.purchase_rate * (1 - r.purchase_rate) / users),
                "extra_revenue_in_period": extra * r.revenue_per_buyer,
                "extra_revenue_per_week": extra * r.revenue_per_buyer * 7 / r.days,
                "per_group_to_prove_purchases": sample_size(r.purchase_rate, extra / r.users / r.purchase_rate),
            }
        )
    out = pd.DataFrame(out)
    total = 2 * out.per_group.max()  # the test is planned with the larger, cautious sample
    out["weeks_for_planned_sample"] = np.ceil(total / out.users_per_week).astype(int)
    out["srm_smaller_group"] = np.floor((total - stats.norm.isf(0.0005) * np.sqrt(total)) / 2).astype(int)  # p < 0.001 from here down
    save(out, "test_design")
    rows = []
    for name, lift in (("low", 0.02), ("base", 0.05), ("high", 0.1)):
        points = leak.sessions_going_on * lift / sessions
        rows.append(
            {
                "scenario": name,
                "cart_step_lift": lift,
                "extra_checkouts": leak.sessions_going_on * lift,
                "signin_sessions": sessions,
                "signin_rate": reached / sessions,
                "points_needed_at_signin": points,
                "lift_needed_at_signin": points / (reached / sessions),
            }
        )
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
            out.append(
                {
                    "case": r.case,
                    "truth": name,
                    "per_group": n,
                    "rule": "one look at the end",
                    "found": rejects(rng.binomial(n, r.baseline, runs), rng.binomial(n, rate, runs), n).mean(),
                }
            )
        step = n // looks
        a, b = (rng.binomial(step, r.baseline, (runs // 4, looks)).cumsum(axis=1) for _ in range(2))
        out.append(
            {
                "case": r.case,
                "truth": "no real effect",
                "per_group": n,
                "rule": f"stop at the first significant of {looks} looks",
                "found": rejects(a, b, step * np.arange(1, looks + 1)).any(axis=1).mean(),
            }
        )
    save(pd.DataFrame(out), "test_simulation")


def gain_range(c):
    """Weekly gain for smaller lifts, and its sampling interval for the planned lift.

    The gain is a fixed share of the revenue of the page's users, so its relative error is that of the revenue sum over users.
    The interval does not cover the assumptions (lift, half quality) or next quarter's traffic.
    """
    out = []
    for case, period in CASES.items():
        r = c.loc[CHOSEN, period]
        week = r.successes * r.buy_after_success * QUALITY * r.revenue_per_buyer * 7 / r.days
        error = np.sqrt(r.revenue_sd**2 + r.revenue_per_user**2) / (r.revenue_per_user * np.sqrt(r.users))
        for lift in (0.02, 0.05, TARGET):
            gain = week * lift
            out.append(
                {
                    "case": case,
                    "lift": lift,
                    "per_week": gain,
                    "per_week_low": gain * (1 - 1.959964 * error),
                    "per_week_high": gain * (1 + 1.959964 * error),
                    "three_months": 13 * gain,
                }
            )
    save(pd.DataFrame(out), "test_gain_range")


def limits(c):
    """What each possible purchase limit needs. A harmless change must pass in 80% of the tests (one-sided 95% bound)."""
    out = []
    for name in (CHOSEN, "information form"):
        for case, period in CASES.items():
            r = c.loc[name, period]
            for points in (0.01, 0.015, 0.02, 0.025, 0.03, MARGIN, 0.05):
                n = np.ceil((stats.norm.ppf(0.95) + stats.norm.ppf(0.8)) ** 2 * 2 * r.purchase_rate * (1 - r.purchase_rate) / points**2)
                out.append(
                    {
                        "candidate": name,
                        "case": case,
                        "limit_points": points,
                        "loss_per_week_at_limit": points * r.users_per_week * r.revenue_per_buyer,
                        "per_group": n,
                        "weeks": np.ceil(2 * n / r.users_per_week),
                    }
                )
    save(pd.DataFrame(out), "test_limits")


def first_choice(c):
    """Sign-in page against information form under two assumptions: the same relative lift, or the same share of leavers won back."""
    out = []
    for name in (CHOSEN, "information form"):
        for case, period in CASES.items():
            r = c.loc[name, period]
            for assumption, lift in (("7% lift", TARGET), ("1 in 10 leavers stay", 0.1 * r.leavers / r.successes)):
                n = sample_size(r.baseline, lift)
                out.append(
                    {
                        "candidate": name,
                        "case": case,
                        "assumption": assumption,
                        "lift": lift,
                        "share_of_leavers": lift * r.successes / r.leavers,
                        "gain_per_week": r.successes * lift * r.buy_after_success * QUALITY * r.revenue_per_buyer * 7 / r.days,
                        "per_group": n,
                        "weeks": np.ceil(2 * n / r.users_per_week),
                    }
                )
    save(pd.DataFrame(out), "test_first_choice")


def expected_value(plan):
    """Three months (13 weeks) of gain with 80% of users on the new page, and the same times the chance of a rollout if the 7% lift is real."""
    rollout = pd.read_csv(RESULTS / "test_safety_rule.csv").query("true_effect == 'expected gain'").set_index("case").all_rules_rollout
    out = [
        {
            "case": r.case,
            "three_months_all_users": 13 * r.extra_revenue_per_week,
            "three_months_80_percent": 0.8 * 13 * r.extra_revenue_per_week,
            "chance_of_rollout": rollout[r.case],
            "expected_value": 0.8 * 13 * r.extra_revenue_per_week * rollout[r.case],
        }
        for r in plan.itertuples()
    ]
    save(pd.DataFrame(out), "test_expected_value")


def other_signins():
    """How many of the sign-in views after the basket may be ordinary sign-ins and not checkout attempts?

    Assumes that basket visitors use the general sign-in link as often as visitors of the home page (high) or of other pages (low).
    """
    p = pd.read_csv(RESULTS / "67_signin_from_other_pages.csv").set_index("page")
    s = pd.read_csv(RESULTS / "58_signin_context.csv").groupby("page_before")[["sessions", "info_later"]].sum()
    total, reached, out = s.sessions["basket"], s.info_later["basket"], []
    for page in ("other", "home"):
        rate, form = p.next_is_signin[page] / p.page_views[page], s.info_later[page] / s.sessions[page]
        n = rate * p.page_views["basket"]
        out.append(
            {
                "rate_from": page,
                "signin_per_page_view": rate,
                "reach_form": form,
                "ordinary_signins": n,
                "of_them_not_reaching_form": n * (1 - form),
                "share_of_lost": n * (1 - form) / (total - reached),
                "form_rate_all": reached / total,
                "form_rate_without_them": (reached - n * form) / (total - n),
            }
        )
    save(pd.DataFrame(out), "test_ordinary_signins")


MARGIN_TWO_SIDED, MARGIN = 0.03, 0.035  # first version of the purchase rule, and the one in the plan


def safety(c, plan, runs=200_000):
    """How often does the purchase rule stop a rollout, for a change that has no effect, helps as planned, or harms?

    Users are drawn as in the test: some reach the form, and only those can buy. The form rate rises as planned in every case;
    the share of them who buy is set so that the purchase rate changes by exactly the assumed number of points.
    """
    rng, extra, out, n = np.random.default_rng(SEED + 1), np.random.default_rng(SEED + 2), [], int(plan.per_group.max())
    wide, one_sided, power = stats.norm.ppf(0.975), stats.norm.ppf(0.95), stats.norm.ppf(0.8)
    plan = plan.set_index("case")
    for case, period in CASES.items():
        r, d = c.loc[CHOSEN, period], plan.loc[case]
        second_moment = (r.revenue_sd**2 + r.revenue_per_user**2) / r.purchase_rate  # mean squared revenue of a buyer
        order_sd = np.sqrt(second_moment - r.revenue_per_buyer**2)
        for truth, change in (
            ("no effect", 0.0),
            ("expected gain", d.expected_purchase_points),
            ("fall of 2 points", -0.02),
            ("fall at the limit", -MARGIN),
        ):
            rates = (r.baseline, r.purchase_rate / r.baseline), (d.target_rate, (r.purchase_rate + change) / d.target_rate)
            form = [rng.binomial(n, reach, runs) for reach, _ in rates]
            buy = [rng.binomial(f, share) / n for f, (_, share) in zip(form, rates)]
            form = [f / n for f in form]
            se = lambda x: np.sqrt((x[0] * (1 - x[0]) + x[1] * (1 - x[1])) / n)
            gain, error = buy[1] - buy[0], se(buy)
            win = (form[1] - form[0]) / se(form) > wide
            true_se = se((r.purchase_rate, r.purchase_rate + change))
            row = {
                "case": case,
                "purchase_rate": r.purchase_rate,
                "per_group": n,
                "true_effect": truth,
                "true_points": change,
                "standard_error": true_se,
            }
            for name, z, margin in (("two_sided_3", wide, MARGIN_TWO_SIDED), ("one_sided_3_5", one_sided, MARGIN)):
                safe = gain - z * error > -margin
                row[name + "_blocked_formula"] = stats.norm.cdf((z * true_se - margin - change) / true_se)
                row[name + "_blocked"] = 1 - safe.mean()
                row[name + "_rollout"] = (win & safe & (gain + wide * error > 0)).mean()
            # All parts of the decision rule: payment page rate and revenue per user must not be clearly lower either.
            # Payment moves in proportion to purchases. The value of an order stays the same.
            pay_share = r.payment_rate / r.purchase_rate
            pay, money = [], []
            for f, b, bought in zip(form, buy, (r.purchase_rate, r.purchase_rate + change)):
                reach = rates[len(pay)][0]
                others = extra.binomial(np.rint((f - b) * n).astype(int), bought * (pay_share - 1) / (reach - bought))
                pay.append(b + others / n)
                orders = np.maximum(np.rint(b * n), 1)
                money.append(b * extra.normal(r.revenue_per_buyer, order_sd / np.sqrt(orders)))
            revenue_error = np.sqrt(sum(b * second_moment - m**2 for b, m in zip(buy, money)) / n)
            holds = (pay[1] - pay[0] + wide * se(pay) > 0) & (money[1] - money[0] + wide * revenue_error > 0)
            row["all_rules_rollout"] = (win & safe & holds).mean()
            row["margin_for_80_percent"] = (one_sided + power) * se((r.purchase_rate, r.purchase_rate))
            row["per_group_for_3_points"] = np.ceil(
                (one_sided + power) ** 2 * 2 * r.purchase_rate * (1 - r.purchase_rate) / MARGIN_TWO_SIDED**2
            )
            row["weeks_for_3_points"] = np.ceil(2 * row["per_group_for_3_points"] / r.users_per_week)
            row["break_even_fall_points"] = d.expected_purchase_points
            row["weeks_for_break_even"] = (
                2
                * (one_sided + power) ** 2
                * 2
                * r.purchase_rate
                * (1 - r.purchase_rate)
                / d.expected_purchase_points**2
                / r.users_per_week
            )
            row["revenue_per_week_at_limit"] = r.users_per_week * MARGIN * r.revenue_per_buyer
            second = np.sqrt(
                r.purchase_rate * (1 - r.purchase_rate) * (1 / (2 * n * 0.8) + 1 / (2 * n * 0.2))
            )  # as many users again, 80 to 20
            row["one_sided_error_at_end"], row["one_sided_error_after_holdout"] = (
                one_sided * true_se,
                one_sided / np.sqrt(1 / true_se**2 + 1 / second**2),
            )
            out.append(row)
    save(pd.DataFrame(out), "test_safety_rule")


if __name__ == "__main__":
    c = candidates(pd.read_csv(RESULTS / "59_test_candidates.csv"))
    save(c, "test_candidates")
    c = c.set_index(["candidate", "period"])
    save(mde_table(c), "test_detectable_effect")
    plan = design(c)
    simulate(plan)
    safety(c, plan)
    gain_range(c)
    other_signins()
    limits(c)
    first_choice(c)
    expected_value(plan)
