"""Check the figures in docs/data_quality.md against the saved query results.

Usage: python tests/test_data_quality_doc.py (it also works with pytest)
Each figure is recomputed from the CSV files. The figure must appear in the document
section named beside it. Figures in the document that no check covers are listed.
"""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = (ROOT / "docs" / "data_quality.md").read_text(encoding="utf-8")


def rows(prefix):
    path = next((ROOT / "results").glob(prefix + "*.csv"))
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pick(prefix, column, **where):
    found = [r for r in rows(prefix) if all(r[k].startswith(v) for k, v in where.items())]
    assert len(found) == 1, (prefix, where, len(found))
    return float(found[0][column])


def n(value):
    return f"{value:,.0f}"


def usd(value):
    return f"${value:,.0f}"


def pct(value, digits=2):
    text = f"{value:.{digits}f}"
    return (text.rstrip("0").rstrip(".") if digits == 2 else text) + "%"


def checks():
    ids, money, sess = rows("12_")[0], rows("13_")[0], rows("10_")[0]
    touch, order = rows("11_")[0], rows("21_")[0]
    period = {r["period"]: {k: float(v) for k, v in r.items() if k != "period"} for r in rows("tracking_periods")}
    early, mid, clean, late = (period[k] for k in ("1-15 Nov", "16-25 Nov", "26 Nov-25 Jan", "26-31 Jan"))
    f = lambda row, key: float(row[key])

    def definition(number, column, span="A"):
        return pick("16_", column, period=span, definition=str(number))

    raw = f(ids, "revenue_usd")
    head = "Headline totals"
    yield head, n(f(sess, "events")), n(f(sess, "users")), n(f(sess, "user_session_pairs")), n(f(ids, "purchase_events"))
    yield head, n(f(ids, "purchasers")), usd(raw), n(definition(3, "orders")), usd(definition(3, "revenue_usd"))
    yield head, "92 of " + n(pick("00_", "daily_tables"))

    one = "1. add_to_cart"
    yield one, n(early["add_to_cart_events"]) + " cart events", n(mid["add_to_cart_events"]), n(clean["add_to_cart_events"])
    yield one, *(pct(p["pct_purchase_sessions_without_cart"], 1) for p in (early, mid, clean))
    yield one, usd(early["revenue_usd_all_events"] + mid["revenue_usd_all_events"])
    carts = {r["event_date"] for r in rows("04_") if r["event_name"] == "add_to_cart"}
    assert not carts & {"20201121", "20201122", "20201123", "20201124"}
    assert min(r["event_date"] for r in rows("04_") if r["event_name"] == "select_item") == "20201123"

    two = "2. Purchases lost"
    yield two, n(late["purchase_events_without_revenue"]) + " of the " + n(late["purchase_events"]), usd(late["revenue_usd_all_events"])
    yield two, "All " + n(pick("17_", "on_order_completed_page", period="26", kind="blank"))
    yield two, n(pick("17_", "events", period="1", kind="blank")), n(clean["purchase_events_without_revenue"]) + " of them"

    three = "3. The usual order ID"
    assert ids["both_ids"] == ids["short_is_last_6_digits_of_full"]
    yield three, n(f(ids, "both_ids")), n(f(ids, "short_null") + f(ids, "short_not_set")), n(f(money, "revenue_but_no_id"))
    yield three, usd(f(ids, "revenue_without_short_id")), n(f(ids, "short_with_several_full_ids")) + " short IDs"
    yield three, n(definition(3, "orders") - definition(2, "orders")), usd(definition(3, "revenue_usd") - definition(2, "revenue_usd"))

    four = "4. Some orders"
    repeats = pick("17_", "revenue_usd", kind="repeat")
    assert all(float(ids[k]) == 0 for k in ("full_with_several_users", "full_with_several_days", "full_with_several_revenues"))
    assert repeats == raw - definition(3, "revenue_usd")
    yield four, n(pick("17_", "events", kind="repeat")), n(pick("17_", "repeat_within_1_min", kind="repeat"))
    yield four, usd(repeats), pct(100 * repeats / raw, 1)

    five = "5. The session source"
    for r in rows("23_"):
        if r["month"] == "all":
            yield five, f"| {n(f(r, 'sessions'))} | {pct(f(r, 'pct_sessions'))} | {n(f(r, 'purchase_sessions'))} |"
    all_classes = [r for r in rows("23_") if r["month"] == "all"]
    yield five, pct(pick("15_", "pct_sessions", evidence="13")), n(pick("15_", "purchase_sessions", evidence="00"))
    yield five, n(pick("15_", "sessions", evidence="08"))
    yield five, *(n(sum(f(r, c) for r in all_classes)) for c in ("with_cpc_medium", "gclid_and_google_organic"))
    assert pick("15_", "sessions", evidence="11") == 0 and pick("15_", "purchase_sessions", evidence="13") == 1

    six = "6. The first acquisition"
    yield (
        six,
        n(pick("19_", "users", user_group="1")),
        pct(pick("19_", "pct_users", user_group="1")),
        n(pick("19_", "users", user_group="4")),
    )
    yield (
        six,
        pct(pick("19_", "pct_purchasers", user_group="1")),
        pct(pick("19_", "pct_revenue", user_group="1")),
        pct(pick("19_", "pct_revenue", user_group="4")),
    )
    yield six, *(pct(f(r, "pct_users")) for r in rows("24_"))
    yield six, pct(sum(f(r, "pct_revenue") for r in rows("24_")[2:]))

    seven = "7. view_item"
    yield seven, *(pct(pick("22_", "pct_events", items_in_event=k)) for k in ("12", "0")), n(sum(f(r, "events") for r in rows("22_")))

    eight = "8. begin_checkout"
    yield eight, n(f(order, "checkout_sessions")), n(f(order, "shipping_sessions"))
    yield eight, f"{n(f(order, 'shipping_before_checkout'))} of {n(f(order, 'purchase_sessions'))}"
    yield eight, f"{early['checkout_events_per_session']:.2f}", f"{clean['checkout_events_per_session']:.2f}"

    yield seven, n(pick("22_", "events", items_in_event="0"))
    product_views = [
        f(r, "view_item_without_items") for r in rows("30_") if r["event_name"] == "view_item" and r["page_kind"] == "product page"
    ]
    assert pick("22_", "events", items_in_event="0") - product_views[0] == 1

    nine = "9. add_to_cart never"
    carts = [r for r in rows("30_") if r["event_name"] == "add_to_cart"]
    assert not any(r["page_kind"] == "product page" for r in carts)
    yield nine, n(sum(f(r, "events") for r in carts)), n(pick("30_", "events", event_name="page_view", page_kind="product page"))
    days = rows("51_")
    yield nine, f"{n(sum(f(r, 'purchase_with_basket') for r in days))} of the {n(sum(f(r, 'purchase_sessions') for r in days))}"

    blank = "Purchases without ID"
    total_blank, early_blank = f(money, "revenue_zero"), pick("26_", "blank_events", period="1", dimension="all")
    tests = {r["dimension"]: r for r in rows("blank_purchase_test")}
    yield blank, n(total_blank), n(pick("26_", "blank_events", period="26", dimension="all")), n(early_blank)
    yield (
        blank,
        f"{tests['day']['groups_with_blanks']} of the {tests['day']['groups']} days",
        f"{tests['day']['its_blanks']} of {tests['day']['its_purchases']}",
    )
    assert float(tests["day"]["p_holm"]) < 0.001 and tests["day"]["group_with_most_blanks"] == "20201230"
    yield blank, *(pct(pick("26_", "pct_blank", period="1", value=v)) for v in ("desktop", "mobile", "tablet", "India", "United States"))
    yield blank, *(f"{float(tests[k]['p_holm']):.2f}" for k in ("device", "browser", "country"))
    for span in ("A", "B"):
        count, revenue = definition(3, "orders", span), definition(3, "revenue_usd", span)
        counted = count + (total_blank if span == "A" else early_blank)
        yield blank, n(count), n(counted), f"${revenue / count:.2f}", f"${revenue / counted:.2f}"

    small = "Smaller problems"
    yield (
        small,
        n(f(sess, "session_ids_shared_by_users")),
        n(f(sess, "sessions_with_a_shared_id")),
        n(f(sess, "sessions_without_session_start")),
    )
    assert float(sess["events_without_user"]) == float(sess["events_without_session_id"]) == 0
    assert rows("25_")[0]["events"] == rows("25_")[0]["matches_utc"]
    assert float(order["purchase_tied_with_payment"]) == 0
    yield small, n(f(order, "events_tied_with_another"))
    yield (
        small,
        pct(pick("14_", "pct_without_earlier_step", step_name="1")),
        usd(pick("14_", "revenue_without_earlier_step", step_name="1")),
    )
    for step in ("3", "5"):
        assert pick("14_", "revenue_without_earlier_step", step_name=step) == 0
        yield small, pct(pick("14_", "pct_without_earlier_step", step_name=step)) + " each"
    for field, kind in (
        ("geo.city", "(not set)"),
        ("geo.region", "(not set)"),
        ("geo.country", "(not set)"),
        ("device.language", "NULL"),
        ("device.web_info.browser", "<Other>"),
    ):
        yield (
            small,
            (
                pct(pick("07_", "pct_events", field=field, value_kind=kind))
                + " of events, "
                + pct(pick("07_", "pct_revenue", field=field, value_kind=kind))
                + " of revenue"
            ),
        )
    yield small, pct(pick("07_", "pct_events", field="geo.metro", value_kind="(not set)")) + " not set"
    yield small, pct(pick("19_", "pct_users", user_group="8")) + " of users, " + pct(pick("19_", "pct_revenue", user_group="8"))
    names = [r for r in rows("09_") if r["event_name"] == "purchase" and r["field"] == "item_name"]
    yield (
        small,
        f"{next(r['item_rows'] for r in names if r['kind'] == '(not set)')} of {n(sum(f(r, 'item_rows') for r in names))} item rows",
    )

    table = "Order definitions"
    for number in range(1, 6):
        yield table, n(definition(number, "orders")), usd(definition(number, "revenue_usd"))
    yield table, n(definition(4, "orders_without_revenue")) + " orders with no revenue"
    yield table, n(definition(3, "orders", "B")), n(definition(3, "purchasers", "B")), usd(definition(3, "revenue_usd", "B"))
    yield table, f"${definition(3, 'average_order_usd', 'B'):.2f}"

    fields = "Revenue fields"
    assert money["revenue_zero"] == money["no_revenue_and_no_id"] and money["currency_usd"] == money["purchase_events"]
    assert all(
        float(money[k]) == 0 for k in ("revenue_null", "revenue_negative", "shipping_present", "refund_present", "revenue_with_cents")
    )
    yield fields, n(f(money, "revenue_zero")), f"${f(money, 'value_usd'):,.2f}", usd(f(money, "item_revenue_usd")), usd(raw)
    yield fields, n(f(money, "item_more_by_over_2") + f(money, "item_less_by_over_2")) + " purchase events", usd(f(money, "tax_usd"))
    yield fields, usd(f(money, "median_order")), usd(f(money, "max_order")), n(f(money, "orders_500_plus")) + " purchase events"
    yield fields, usd(f(money, "revenue_500_plus")), pct(100 * f(money, "revenue_500_plus") / raw, 1)

    new = "New users"
    assert float(touch["touch_only"]) == 0
    yield new, n(f(touch, "users_with_first_visit")), n(f(touch, "users_first_touch_in_period")), n(f(touch, "event_only")) + " users"
    yield new, n(f(touch, "neither")), pct(100 * f(touch, "neither") / f(touch, "users"), 1), n(f(touch, "users_without_first_touch"))

    public = "Comparison with public"
    for value in (f(ids, "distinct_short_raw"), f(sess, "users"), f(ids, "purchase_events"), f(ids, "purchasers")):
        yield public, f"| {n(value)} |"
    yield public, usd(raw), usd(repeats)


def section(title):
    parts = re.split(r"^#+ ", DOC, flags=re.M)
    found = [p for p in parts if p.startswith(title)]
    assert len(found) == 1, title
    return found[0]


def test_document_matches_results():
    seen, wrong, count = {}, [], 0
    for title, *figures in checks():
        seen.setdefault(title, "")
        for figure in figures:
            count += 1
            seen[title] += " " + figure
            if not re.search(r"(?<![\d,.])" + re.escape(figure) + r"(?![\d]|,\d|\.\d)", section(title)):
                wrong.append((title, figure))
    assert not wrong, wrong
    for title, covered in seen.items():
        text = re.sub(r"\[[^\]]*\]\([^)]*\)", "", section(title))
        known = set(re.findall(r"\d[\d,.]*\d|\d", covered))
        left = [x for x in re.findall(r"\d[\d,.]*\d|\d", text) if x not in known]
        print(f"{title}: not covered: {left}")
    print(f"{count} figures match the saved results.")


if __name__ == "__main__":
    test_document_matches_results()
