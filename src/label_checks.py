"""Test whether device, country and channel labels carry real information. Reads results/52_label_checks.csv.

1. Scripted sessions against other first sessions of the same period: one script should not share the visitors' mix.
2. Country against browser language (sql/53): real countries differ in language.
3. Channel against the Google click ID key: ad clicks should be labelled paid search more often.
4. All three labels against browsers seen before (no first_visit event, sql/66). Values with at least 500 users.
5. Hour of day over all sessions. It is flat, so hours are not real and cannot be used as a test.
Cramer's V is 0 when two fields are unrelated and 1 when one fixes the other.
"""

import numpy as np
import pandas as pd
from scipy import stats

from common import *


def compare(name, table):
    chi, p, dof, _ = stats.chi2_contingency(table)
    v = np.sqrt(chi / (table.to_numpy().sum() * (min(table.shape) - 1)))
    return {"check": name, "rows": int(table.to_numpy().sum()), "chi_square": chi, "degrees_of_freedom": dof, "p": p, "cramers_v": v}


def main():
    d = pd.read_csv(RESULTS / "52_label_checks.csv")
    out, mixes = [], []
    first = d[d.new_session & d.to_15_dec]
    for label in ("device", "country", "channel"):
        t = first[first.label == label].pivot_table(index="value", columns="scripted", values="sessions", aggfunc="sum", fill_value=0)
        out.append(compare(f"{label}: scripted against other first sessions", t))
        mix = (t / t.sum()).reset_index()
        mix.columns = ["value", "share_other", "share_scripted"]
        mixes.append(mix.assign(label=label, scripted_sessions=t[True].to_numpy()))
    real = d[~d.scripted]
    c = real[real.label == "country"].pivot_table(index="value", columns="hour", values="sessions", aggfunc="sum", fill_value=0)
    language = pd.read_csv(RESULTS / "53_language_and_system.csv", keep_default_na=False)
    language = language[language.pair == "country and language"].pivot_table(
        index="a", columns="b", values="users", aggfunc="sum", fill_value=0
    )
    out.append(compare("country against browser language, users", language))
    g = real[(real.label == "channel") & real.new_session].pivot_table(index="value", columns="has_gclid", values="sessions", aggfunc="sum")
    out.append(compare("channel against click ID key, first sessions", g))
    seen = pd.read_csv(RESULTS / "66_labels_and_first_visit.csv")
    for label in ("channel", "device", "country"):
        t = seen[seen.label == label].pivot_table(index="value", columns="has_first_visit", values="users", aggfunc="sum", fill_value=0)
        out.append(compare(f"{label} against first_visit event, users", t[t.sum(axis=1) >= 500]))
    save(pd.DataFrame(out), "label_checks", 8)
    save(pd.concat(mixes)[["label", "value", "scripted_sessions", "share_scripted", "share_other"]], "label_mixes")
    shares = language.div(language.sum(axis=1), axis=0)
    shares.insert(0, "users", language.sum(axis=1))
    save(shares.reset_index().rename(columns={"a": "country"}), "label_country_language")
    hours = c.sum() / c.to_numpy().sum()
    save(
        pd.DataFrame([{"sessions": int(c.to_numpy().sum()), "lowest_hour_share": hours.min(), "highest_hour_share": hours.max()}]),
        "label_hours",
    )
    shares = (g / g.sum()).rename(columns={False: "share_without_click_id", True: "share_with_click_id"})
    save(
        shares.join(g.rename(columns={False: "sessions_without_click_id", True: "sessions_with_click_id"})).reset_index(),
        "label_channel_click_id",
    )


if __name__ == "__main__":
    main()
