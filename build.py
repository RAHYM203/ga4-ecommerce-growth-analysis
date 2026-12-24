"""Rebuild the whole project with one command.

python build.py --offline     from the saved results/, without BigQuery: tests, charts, memo and dashboard
python build.py               everything: SQL, tables, statistics, then the offline part (needs GCP_PROJECT and a Google login)
python build.py --skip-audit  like the full build, but keeps the saved results of the audit queries sql/00 to sql/31 (about 36 GB less)
"""

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TABLES = ["40", "41", "42", "43", "44", "45", "46", "47", "48"]  # one after the other: later tables use earlier ones


def run(script, *args):
    start = time.time()
    done = subprocess.run(
        [sys.executable, str(ROOT / script), *args],
        cwd=ROOT,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
    )
    if done.returncode:
        sys.exit(f"{done.stdout}\nStopped: {script} failed.")
    lines = done.stdout.strip().splitlines()
    print(
        f"{script} {' '.join(Path(a).name for a in args)}\n   {lines[-1][:150] if lines else 'done'} ({time.time() - start:.0f} s)",
        flush=True,
    )


def queries(numbers):
    return [str(p.relative_to(ROOT)) for p in sorted((ROOT / "sql").glob("*.sql")) if p.name[:2] in numbers]


def online(skip_audit):
    if not os.environ.get("GCP_PROJECT"):
        sys.exit("Set GCP_PROJECT to your Google Cloud project, or use --offline.")
    if not skip_audit:
        run("src/run_sql.py", *queries([f"{i:02d}" for i in range(40)]))
    for number in TABLES:
        run("src/run_sql.py", *queries([number]))
    run("src/run_sql.py", *queries([str(i) for i in range(50, 100)]))
    run("src/export_tables.py")
    with ThreadPoolExecutor(3) as pool:  # independent of each other
        list(
            pool.map(
                run,
                [
                    f"src/{name}.py"
                    for name in ("robustness", "analysis_funnel", "analysis_channels", "analysis_retention", "analysis_items")
                ],
            )
        )
    run("tests/test_tables.py")


def offline():
    for name in (
        "summarise_periods",
        "blank_purchase_test",
        "label_checks",
        "rule_effect",
        "test_plan",
        "make_charts",
        "make_memo_pdf",
        "make_dashboard_data",
    ):
        run(f"src/{name}.py")
    for name in ("test_data_quality_doc", "test_findings_doc", "test_unlisted_numbers", "test_documents"):
        run(f"tests/{name}.py")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true")
    mode.add_argument("--skip-audit", action="store_true")
    options = parser.parse_args()
    if not options.offline:
        online(options.skip_audit)
    offline()
    print("\nAll steps finished. Open docs/index.html to see the dashboard.")
