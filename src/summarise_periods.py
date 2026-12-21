"""Add up the daily results (SQL files 06 and 18) by tracking period.

Usage: python src/summarise_periods.py
Reads saved CSV files only, so it costs nothing. Writes results/tracking_periods.csv.
"""

import csv
from pathlib import Path

RESULTS = Path(__file__).resolve().parent.parent / "results"
PERIODS = [
    ("1-15 Nov", "20201101", "20201115"),
    ("16-25 Nov", "20201116", "20201125"),
    ("26 Nov-25 Jan", "20201126", "20210125"),
    ("26-31 Jan", "20210126", "20210131"),
]
STEPS = [
    "sessions",
    "view_item",
    "add_to_cart",
    "begin_checkout",
    "add_shipping_info",
    "add_payment_info",
    "purchase",
    "purchase_without_cart",
    "purchase_without_view",
]


def read(name):
    with (RESULTS / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def total(rows, day_column, column, start, end):
    return sum(float(r[column]) for r in rows if start <= r[day_column] <= end)


def main():
    steps = read("18_session_steps_by_day.csv")
    events = read("06_ecommerce_fields_by_day.csv")
    purchases = [r for r in events if r["event_name"] == "purchase"]
    carts = [r for r in events if r["event_name"] == "add_to_cart"]
    checkouts = [r for r in events if r["event_name"] == "begin_checkout"]
    out = []
    for name, start, end in PERIODS:
        row = {"period": name}
        for column in STEPS:
            row[column] = int(total(steps, "day", column, start, end))
        row["pct_purchase_sessions_without_cart"] = round(100 * row["purchase_without_cart"] / row["purchase"], 1)
        row["add_to_cart_events"] = int(total(carts, "event_date", "events", start, end))
        row["checkout_events_per_session"] = round(total(checkouts, "event_date", "events", start, end) / row["begin_checkout"], 2)
        row["purchase_events"] = int(total(purchases, "event_date", "events", start, end))
        row["purchase_events_without_revenue"] = int(total(purchases, "event_date", "purchase_no_revenue", start, end))
        row["purchase_events_without_short_id"] = int(total(purchases, "event_date", "purchase_no_id", start, end))
        row["revenue_usd_all_events"] = total(purchases, "event_date", "revenue_usd", start, end)
        out.append(row)
    with (RESULTS / "tracking_periods.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=out[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)


if __name__ == "__main__":
    main()
