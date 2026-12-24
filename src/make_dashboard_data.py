"""Copy the CSV files and the three SQL files that the dashboard shows into docs/dashboard_data.js, text unchanged. A script file also works without a web server."""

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
    "funnel_rates",
]
SQL = {
    "SQL: the table with one row for each visit": "41_table_sessions",
    "SQL: the funnel rules": "48_view_funnel_sessions",
    "SQL: the funnel": "55_funnel_without_scripts",
}

if __name__ == "__main__":
    text = {name: (RESULTS / f"{name}.csv").read_text(encoding="utf-8") for name in FILES}
    sql = {title: (ROOT / "sql" / f"{name}.sql").read_text(encoding="utf-8") for title, name in SQL.items()}
    out = ROOT / "docs" / "dashboard_data.js"
    out.write_text(
        "// Made by src/make_dashboard_data.py from results/ and sql/. Do not edit.\n"
        + f"window.CSV = {json.dumps(text, indent=0)};\nwindow.SQL = {json.dumps(sql, indent=0)};\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"Dashboard data saved in {out.relative_to(ROOT)}, {out.stat().st_size / 1000:.0f} kB")
