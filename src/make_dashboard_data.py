"""Copy the CSV files that the dashboard needs into docs/dashboard_data.js, text unchanged. A script file also works without a web server."""

import json

from common import RESULTS, ROOT

FILES = [
    "60_daily_funnel",
    "rule_effect",
    "rule_cost",
    "scripted_totals",
    "retention_weekly",
    "channels",
    "label_channel_click_id",
    "label_country_language",
    "58_signin_context",
    "62_product_view_recording",
    "66_labels_and_first_visit",
    "opportunity",
    "test_design",
    "test_safety_rule",
    "test_candidates",
    "63_signin_to_form_by_visitor",
    "test_limits",
    "test_first_choice",
    "test_expected_value",
]

if __name__ == "__main__":
    text = {name: (RESULTS / f"{name}.csv").read_text(encoding="utf-8") for name in FILES}
    out = ROOT / "docs" / "dashboard_data.js"
    out.write_text(
        "// Made by src/make_dashboard_data.py from results/. Do not edit.\nwindow.CSV = " + json.dumps(text, indent=0) + ";\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Dashboard data saved in {out.relative_to(ROOT)}, {out.stat().st_size / 1000:.0f} kB")
