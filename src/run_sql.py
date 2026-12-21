"""Run SQL files in BigQuery and save each result as a CSV file.

Usage: python src/run_sql.py sql/00_access_check.sql [more.sql ...]

Needs the GCP_PROJECT environment variable and Application Default Credentials.
Each query is dry-run first. Its estimated bytes are added to
results/query_log.csv, and the script stops before the total passes 100 GB
(or MAX_LOGGED_GB, for a copy in another project).
"""
import csv
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from google.cloud import bigquery

RESULTS = Path(__file__).resolve().parent.parent / "results"
LOG = RESULTS / "query_log.csv"
MAX_TOTAL_BYTES = int(os.environ.get("MAX_LOGGED_GB", 100)) * 10**9


def logged_bytes():
    if not LOG.exists():
        return 0
    with LOG.open(newline="", encoding="utf-8") as f:
        return sum(int(row["bytes"]) for row in csv.DictReader(f))


def log_query(sql_file, size):
    is_new = not LOG.exists()
    with LOG.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        if is_new:
            writer.writerow(["run_at_utc", "sql_file", "bytes"])
        run_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        writer.writerow([run_at, sql_file.name, size])


def start(client, sql_file):
    """Dry-run and log one file, then start the real query without waiting."""
    sql = sql_file.read_text(encoding="utf-8")
    dry_run = client.query(
        sql, job_config=bigquery.QueryJobConfig(dry_run=True, use_query_cache=False)
    )
    size = dry_run.total_bytes_processed
    total = logged_bytes() + size
    if total > MAX_TOTAL_BYTES:
        sys.exit(f"Stopped before {sql_file.name}: total would be {total:,} bytes.")
    log_query(sql_file, size)
    return client.query(sql), size


def save(sql_file, job, size):
    rows = job.result()
    if job.statement_type != "SELECT":  # CREATE statements return no rows
        print(f"{sql_file.name}: {size:,} bytes, done")
        return
    out = RESULTS / f"{sql_file.stem}.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow([field.name for field in rows.schema])
        writer.writerows(row.values() for row in rows)
    print(f"{sql_file.name}: {size:,} bytes, {rows.total_rows} rows -> {out.name}")


def main():
    project = os.environ.get("GCP_PROJECT")
    if not project or len(sys.argv) < 2:
        sys.exit("Set GCP_PROJECT and pass at least one SQL file.")
    RESULTS.mkdir(exist_ok=True)
    client = bigquery.Client(project=project)
    files = [Path(path) for path in sys.argv[1:]]
    jobs = [(sql_file, *start(client, sql_file)) for sql_file in files]
    for sql_file, job, size in jobs:
        save(sql_file, job, size)


if __name__ == "__main__":
    main()
