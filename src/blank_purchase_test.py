"""Test whether purchases without ID and revenue cluster by day, device, browser, system or country.

Usage: python src/blank_purchase_test.py. Reads results/26_blank_purchases.csv (1 Nov to 25 Jan only).
Chi-square test per dimension with a fixed-seed permutation p-value, because many days have few purchases.
"""

from pathlib import Path

import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parent.parent / "results"


def main():
    table = pd.read_csv(RESULTS / "26_blank_purchases.csv", dtype={"value": str})
    table = table[table.period == "1 Nov to 25 Jan"]
    rng = np.random.default_rng(20261221)
    out = []
    for name, part in table[table.dimension != "all"].groupby("dimension"):
        n, x = part.purchase_events.to_numpy(), part.blank_events.to_numpy()
        expected = n * x.sum() / n.sum()
        stat = ((x - expected) ** 2 / expected).sum()
        draws = rng.multivariate_hypergeometric(n, x.sum(), size=20000)
        p = (1 + (((draws - expected) ** 2 / expected).sum(axis=1) >= stat).sum()) / 20001
        top = part.sort_values("blank_events", ascending=False).iloc[0]
        out.append(
            {
                "dimension": name,
                "groups": len(part),
                "groups_with_blanks": int((x > 0).sum()),
                "p_value": round(p, 5),
                "group_with_most_blanks": top.value,
                "its_blanks": top.blank_events,
                "its_purchases": top.purchase_events,
            }
        )
    result = pd.DataFrame(out)
    result["p_holm"] = 0.0
    running = 0
    for rank, i in enumerate(result.p_value.sort_values().index):
        running = max(running, min(1, result.p_value[i] * (len(result) - rank)))
        result.loc[i, "p_holm"] = round(running, 5)
    result.to_csv(RESULTS / "blank_purchase_test.csv", index=False, lineterminator="\n")
    print(result.to_string())


if __name__ == "__main__":
    main()
