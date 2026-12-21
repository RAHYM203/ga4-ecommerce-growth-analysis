"""Checks on the analysis tables. Run: python tests/test_tables.py (or pytest). Needs src/export_tables.py first."""

import csv
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
T = {n: pd.read_parquet(ROOT / "data" / f"{n}.parquet") for n in ("sessions", "orders", "users", "session_products")}
KEY = ["user_key", "session_id"]


def result(prefix):
    path = next((ROOT / "results").glob(prefix + "*.csv"))
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_keys_are_unique_and_filled():
    for name, key in (("sessions", KEY), ("orders", ["order_id"]), ("users", ["user_key"]), ("session_products", KEY + ["product"])):
        assert not T[name].duplicated(key).any(), name
        assert not T[name][key].isna().any().any(), name


def test_dates_in_range():
    for name, column in (("sessions", "day"), ("orders", "day"), ("users", "first_day"), ("session_products", "day")):
        assert T[name][column].between("20201101", "20210131").all(), name


def test_tables_join_completely():
    sessions = T["sessions"].set_index(KEY).index
    for name in ("orders", "session_products"):
        assert T[name].set_index(KEY).index.isin(sessions).all(), name
    assert set(T["sessions"].user_key) == set(T["users"].user_key)


def test_totals_match_phase_1():
    audit, sessions = result("12_")[0], result("10_")[0]
    order = next(r for r in result("16_") if r["period"].startswith("A") and r["definition"].startswith("3"))
    assert len(T["users"]) == int(sessions["users"])
    assert len(T["sessions"]) == int(sessions["user_session_pairs"])
    assert T["sessions"].events.sum() == int(sessions["events"])
    assert len(T["orders"]) == int(order["orders"]) and T["orders"].revenue.sum() == float(order["revenue_usd"])
    assert T["orders"].user_key.nunique() == int(order["purchasers"])
    assert T["session_products"].revenue.sum() == float(order["item_revenue_usd"])
    assert T["sessions"].steps.fillna("").str.count("O").sum() == int(audit["purchase_events"])
    views = {r["items_in_event"]: int(r["events"]) for r in result("22_")}
    assert T["sessions"].steps.fillna("").str.count("V").sum() == views["0 items"]
    assert T["sessions"].steps.fillna("").str.count("L").sum() == sum(views.values()) - views["0 items"]


def test_segments_add_up():
    orders = (
        T["orders"].merge(T["users"][["user_key", "channel", "channel_alt"]], on="user_key").merge(T["sessions"][KEY + ["device"]], on=KEY)
    )
    assert len(orders) == len(T["orders"])
    for segment in ("channel", "channel_alt", "device"):
        assert orders[segment].notna().all()
        assert orders.groupby(segment).revenue.sum().sum() == T["orders"].revenue.sum()
    assert T["users"].groupby("channel").size().sum() == len(T["users"])


def test_funnel_steps_never_increase():
    for row in result("50_"):
        steps = [int(row[k]) for k in ("sessions", "product_view", "cart", "checkout", "payment", "purchase")]
        assert steps == sorted(steps, reverse=True), row["definition"]
        assert steps[-1] <= int(row["all_purchase_sessions"])


def test_funnel_sql_matches_python():
    s = T["sessions"]
    steps = s[s.day.between("20201126", "20210125")].steps.fillna("")
    row = result("50_")[0]
    pattern = ""
    for name, letter in (("product_view", "V"), ("cart", "[AB]"), ("checkout", "K"), ("payment", "P"), ("purchase", "O")):
        pattern += (".*" if pattern else "") + letter
        assert steps.str.contains(pattern).sum() == int(row[name]), name


def test_every_order_has_a_purchase_event_in_its_session():
    joined = T["orders"].merge(T["sessions"][KEY + ["steps"]], on=KEY)
    assert joined.steps.str.contains("O").all()


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("ok  ", name)
