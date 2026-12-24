"""Draw the charts for the README, memo and documents from results/. One finding per chart, bars start at zero."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter

from common import RESULTS, ROOT

OUT = ROOT / "docs" / "charts"
# The colours of the dashboard (docs/dashboard.css): blue for the main series, ink or grey for the one next to it.
BLUE, DARK, RAW = "#2b48ff", "#08090f", "#7d8398"
INK, SOFT, GRID, AXIS = "#08090f", "#484d5e", "#e4e7f1", "#cdd2e0"
SOURCE = "Google's obfuscated GA4 sample from the Google Merchandise Store. "
plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
        "font.size": 12,
        "text.color": INK,
        "axes.labelcolor": SOFT,
        "xtick.color": SOFT,
        "ytick.color": SOFT,
        "axes.edgecolor": AXIS,
        "axes.linewidth": 1,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
    }
)


def csv(name):
    return pd.read_csv(RESULTS / f"{name}.csv")


def figure(title, subtitle, height=4.6, legend=False):
    fig, ax = plt.subplots(figsize=(9, height), layout="constrained")
    fig.get_layout_engine().set(rect=(0.01, 0.07, 0.97, 0.70 if legend else 0.75), w_pad=0.05)
    fig.text(0.02, 0.965, title, fontsize=16, fontweight="bold", va="top")
    fig.text(0.02, 0.895, subtitle, fontsize=11.5, color=SOFT, va="top")
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_axisbelow(True)
    return fig, ax


def finish(fig, name, note):
    fig.text(0.02, 0.02, SOURCE + note, fontsize=9.5, color=SOFT)
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", dpi=180, metadata={"Software": None})
    plt.close(fig)


def funnel():
    r = csv("funnel_rates").query("dimension == 'all'").set_index(["from_step", "to_step"])
    steps = [
        ("sessions", "view", "Product view recorded"),
        ("view", "cart", "Reached the cart"),
        ("cart", "checkout", "Began checkout"),
        ("checkout", "payment", "Entered payment"),
        ("payment", "purchase", "Bought"),
    ]
    fig, ax = figure(
        "Three in four product view visits do not go on to the cart",
        "Visits that reached each step in order, 26 November 2020 to 25 January 2021",
    )
    values = [r.loc[(a, b), "to_sessions"] for a, b, _ in steps]
    labels = [label if i == 0 else f"{label}\n{r.loc[(a, b), 'rate']:.1%} of the step before" for i, (a, b, label) in enumerate(steps)]
    bars = ax.barh(labels, values, height=0.5, color=BLUE)
    ax.bar_label(bars, [f"{v:,.0f}" for v in values], padding=6, fontsize=12, color=INK)
    ax.invert_yaxis()
    ax.spines["bottom"].set_visible(False)
    ax.set_xlim(0, max(values) * 1.12)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax.grid(axis="x", color=GRID)
    ax.set_xlabel("Visits")
    finish(fig, "funnel", "Traffic that looks automated left out.")


def grouped(name, title, subtitle, groups, note):
    """groups: list of (label, colour, four step rates)"""
    names = ["Product view\nto cart", "Cart\nto checkout", "Checkout\nto payment", "Payment\nto purchase"]
    fig, ax = figure(title, subtitle, legend=True)
    for k, (label, colour, values) in enumerate(groups):
        x = [i + (k - 0.5) * 0.34 for i in range(4)]
        ax.bar_label(
            ax.bar(x, values, width=0.31, color=colour, label=label), [f"{v:.0%}" for v in values], padding=4, fontsize=11.5, color=INK
        )
    ax.set_xticks(range(4), names)
    ax.set_ylim(0, 0.92)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8])
    ax.yaxis.set_major_formatter(PercentFormatter(1, 0))
    ax.grid(axis="y", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.set_ylabel("Share of visits that go on")
    fig.legend(loc="upper left", bbox_to_anchor=(0.012, 0.865), ncols=2, frameon=False, fontsize=11.5, handlelength=1, handleheight=1)
    finish(fig, name, note)


STEP_PAIRS = [("view", "cart"), ("cart", "checkout"), ("checkout", "payment"), ("payment", "purchase")]


def automated():
    e = csv("rule_effect")
    rates = [[e[f"{a}_to_{b}"][i] for a, b in STEP_PAIRS] for i in (0, 1)]
    grouped(
        "automated_traffic",
        "Traffic that looks automated exaggerated the payment problem",
        "Share of visits that go on to the next step, 26 November 2020 to 25 January 2021",
        [("All traffic", RAW, rates[0]), ("Without traffic that looks automated", BLUE, rates[1])],
        "About 53 such first visits a day opened the same cap page.",
    )


def visitors():
    r = csv("funnel_rates").query("dimension == 'visitor'").set_index(["group", "from_step", "to_step"]).rate
    grouped(
        "new_and_returning",
        "New visitors drop out more often at every step",
        "Share of visits that go on to the next step, 26 November 2020 to 25 January 2021",
        [
            ("New visitors", DARK, [r[("new", *p)] for p in STEP_PAIRS]),
            ("Returning visitors", BLUE, [r[("returning", *p)] for p in STEP_PAIRS]),
        ],
        "Traffic that looks automated left out.",
    )


def buying_rate():
    d = csv("60_daily_funnel")
    d = d[~d.scripted & (d.day >= 20201102)]
    week = pd.to_datetime(d.day.astype(str)).dt.to_period("W").dt.start_time
    w = d.groupby(week)[["sessions", "buying_sessions"]].sum()
    w = w[w.index <= "2021-01-18"]
    rate = w.buying_sessions / w.sessions
    fig, ax = figure(
        "Buying began to fall before Christmas and partly recovered in January", "Visits with a purchase as a share of all visits, by week"
    )
    ax.plot(rate.index, rate, color=BLUE, lw=2, marker="o", ms=7, mec="white", mew=1.5)
    ax.axvline(pd.Timestamp("2020-12-24"), color=SOFT, lw=1.5, ls=(0, (6, 4)))
    ax.text(pd.Timestamp("2020-12-25"), rate.max() * 1.1, "24 December", color=SOFT, va="center", fontsize=11.5)
    for i in (rate.argmax(), rate.argmin(), len(rate) - 1):
        ax.annotate(f"{rate.iloc[i]:.1%}", (rate.index[i], rate.iloc[i]), xytext=(0, 10), textcoords="offset points", ha="center")
    ax.set_ylim(0, rate.max() * 1.2)
    ax.set_xticks(rate.index[::2], [f"{t.day} {t:%b}" for t in rate.index[::2]])
    ax.yaxis.set_major_formatter(PercentFormatter(1, 1))
    ax.grid(axis="y", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Week starting")
    ax.set_ylabel("Visits that buy")
    finish(fig, "buying_rate", "Traffic that looks automated left out. One season only.")


def channels():
    c = csv("channels").query("rule == 'channel'").replace("Unattributable", "Hidden source").sort_values("users", ascending=False)
    fig, ax = figure(
        "Channel labels cannot be trusted, so do not compare channels",
        "Users with an order as a share of all users, with 95% intervals, 1 November 2020 to 25 January 2021",
        4.2,
    )
    ax.errorbar(
        c.conversion,
        c.channel,
        xerr=[c.conversion - c.conversion_low, c.conversion_high - c.conversion],
        fmt="o",
        color=BLUE,
        ms=9,
        lw=2,
        capsize=0,
    )
    for x, y in zip(c.conversion, range(len(c))):
        ax.annotate(f"{x:.2%}", (x, y), xytext=(0, 11), textcoords="offset points", ha="center")
    ax.set_ylim(len(c) - 0.5, -0.6)
    ax.set_xlim(0, 0.0205)
    ax.set_xticks([0, 0.005, 0.01, 0.015, 0.02])
    ax.xaxis.set_major_formatter(PercentFormatter(1, 1))
    ax.grid(axis="x", color=GRID)
    ax.set_xlabel("Users with an order")
    finish(fig, "channels", "More users with a hidden source had visited before.")


def detectable():
    m, design = csv("test_detectable_effect"), csv("test_design").set_index("case")
    fig, ax = figure(
        "With traffic as after Christmas, 12 weeks can show a rise of about 4 points",
        "Smallest rise in the share of users who reach the name and address form that the test can detect",
        legend=True,
    )
    target = design.target_points["cautious"] * 100
    for case, colour, label, below in (
        ("cautious", BLUE, "Cautious: 25 December to 18 January", False),
        ("optimistic", DARK, "Optimistic: 26 November to 18 January", True),
    ):
        k = m[m.case == case]
        ax.plot(k.weeks, k.form_points * 100, color=colour, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=label)
    ax.axhline(target, color=SOFT, lw=1.5, ls=(0, (6, 4)))
    ax.text(24, target + 0.25, f"Planned effect: {target:.1f} points", color=SOFT, ha="right", fontsize=11.5)
    ax.set_ylim(0, 10.5)
    ax.set_xticks([2, 4, 6, 8, 10, 12, 16, 24])
    ax.grid(axis="y", color=GRID)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Weeks of test")
    ax.set_ylabel("Percentage points")
    fig.legend(loc="upper left", bbox_to_anchor=(0.012, 0.865), ncols=2, frameon=False, fontsize=11.5)
    finish(fig, "detectable_effect", "80% power, 5% level.")


if __name__ == "__main__":
    for draw in (funnel, automated, visitors, buying_rate, channels, detectable):
        draw()
    print(f"Charts saved in {OUT.relative_to(ROOT)}")
