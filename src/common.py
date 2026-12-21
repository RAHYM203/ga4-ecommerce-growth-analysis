"""Shared pieces for the Phase 3 analysis: windows, funnel steps and the user-level bootstrap."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse, stats

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
FUNNEL_WINDOW = ("20201126", "20210125")
REVENUE_WINDOW = ("20201101", "20210125")
KEY = ["user_key", "session_id"]
STEPS = ["view", "cart", "checkout", "payment", "purchase"]
MAIN = ["V", "[AB]", "K", "P", "O"]
SEED = 20261221
REPS = 2000


def load(name):
    return pd.read_parquet(ROOT / "data" / f"{name}.parquet")


SCRIPT_PRODUCT, SCRIPT_END = "YouTube Twill Sandwich Cap Black", "20201215"


def scripted_users():
    """Users whose first session opened one cap's page up to 15 December: traffic that looks automated (docs/data_quality.md). Same rule as sql/47."""
    p = load("session_products")
    p = p[(p["product"] == SCRIPT_PRODUCT) & p.viewed][KEY].drop_duplicates()
    s = load("sessions")
    s = s[(s.session_number == 1) & (s.day <= SCRIPT_END)].merge(p, on=KEY)
    return set(s.user_key)


def clean(frame):
    """Drop every row of a scripted user."""
    return frame[~frame.user_key.isin(scripted_users())]


def sessions_with_context(window, keep_scripted=False):
    """Sessions in the window with the user's channels, order count and revenue. Scripted users are left out."""
    s = load("sessions")
    s = s[s.day.between(*window)].copy()
    s["steps"] = s.steps.fillna("")
    if not keep_scripted:
        s = clean(s)
    s = s.merge(load("users")[["user_key", "channel", "channel_alt"]], on="user_key")
    o = load("orders")
    o = o[o.day <= window[1]].groupby(KEY).agg(orders=("order_id", "size"), revenue=("revenue", "sum")).reset_index()
    s = s.merge(o, on=KEY, how="left").fillna({"orders": 0, "revenue": 0.0})
    s["visitor"] = np.where(s.session_number == 1, "new", "returning")
    s["bought"] = s.steps.str.contains("O")
    return s.astype({"orders": float, "revenue": float})


DINO_PATH = "/Google+Dino+Game+Tee"


def opened_dino_page(s):
    """True for sessions that opened the page of the Google Dino Game Tee, where most product views are not recorded (docs/data_quality.md)."""
    p = load("product_pages")
    keys = pd.MultiIndex.from_frame(p[p.path.str.endswith(DINO_PATH) & (p.page_views > 0)][KEY])
    return pd.MultiIndex.from_frame(s[KEY]).isin(keys)


def add_funnel(s, letters=MAIN, prefix=""):
    """Add one True/False column per step. A step counts only after all earlier steps, in time order."""
    pattern = ""
    for step, letter in zip(STEPS, letters):
        pattern += (".*" if pattern else "") + letter
        s[prefix + step] = s.steps.str.contains(pattern)
    return s


def user_bootstrap(users, columns, reps=REPS, seed=SEED):
    """Resample users with Poisson(1) weights. Returns column totals and a reps x columns array of totals.

    All rows of a user get the same weight, so repeated sessions and orders of a user stay together.
    """
    codes = pd.factorize(users)[0]
    x = np.column_stack([np.asarray(c, dtype=float) for c in columns.values()])
    rows, cols = np.nonzero(x)
    m = sparse.csr_matrix((x[rows, cols], (codes[rows], cols)), shape=(codes.max() + 1, x.shape[1]))
    m = m[np.diff(m.indptr) > 0]
    rng = np.random.default_rng(seed)
    draws = [(m.T @ rng.poisson(1.0, (m.shape[0], 100)).astype(np.float32)).T for _ in range(reps // 100)]
    names = list(columns)
    return pd.Series(x.sum(axis=0), names), pd.DataFrame(np.vstack(draws), columns=names)


def interval(draws):
    draws = np.asarray(draws, dtype=float)
    return np.nanpercentile(draws, 2.5), np.nanpercentile(draws, 97.5)


def p_value(estimate, draws):
    """Two-sided p-value from the bootstrap standard error."""
    se = np.nanstd(np.asarray(draws, dtype=float), ddof=1)
    return 2 * stats.norm.sf(abs(estimate) / se) if se > 0 else 1.0


def holm(p):
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    adjusted = np.maximum.accumulate(p[order] * (len(p) - np.arange(len(p))))
    out = np.empty(len(p))
    out[order] = np.minimum(adjusted, 1)
    return out


def benjamini_hochberg(p):
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)[::-1]
    ranks = np.arange(len(p), 0, -1)
    out = np.empty(len(p))
    out[order] = np.minimum(np.minimum.accumulate(p[order] * len(p) / ranks), 1)
    return out


def save(frame, name, digits=6):
    frame.round(digits).to_csv(RESULTS / f"{name}.csv", index=False, lineterminator="\n")
    print(f"\n== {name}\n{frame.round(4).to_string(max_colwidth=46)}")
