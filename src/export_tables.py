"""Copy the analysis tables from BigQuery to data/*.parquet for the Python statistics.

Usage: python src/export_tables.py (needs GCP_PROJECT). data/ is not in git.
Reading table rows directly is free: no query is run.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from google.cloud import bigquery

DATA = Path(__file__).resolve().parent.parent / "data"
TABLES = {
    "sessions": ["user_key", "session_id"],
    "orders": ["order_id"],
    "users": ["user_key"],
    "session_products": ["user_key", "session_id", "product"],
    "product_pages": ["user_key", "session_id", "path"],
}


def export(name):
    client = bigquery.Client(project=os.environ["GCP_PROJECT"])
    rows = client.list_rows(client.get_table(f"ga4_growth.{name}"), page_size=50000)
    frame = rows.to_dataframe(create_bqstorage_client=False)
    # BigQuery returns rows in any order. The bootstrap draws depend on it, so fix the order.
    frame = frame.sort_values(TABLES[name], kind="stable", ignore_index=True)
    frame.to_parquet(DATA / f"{name}.parquet", index=False)
    return f"{name}: {len(frame):,} rows"


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(export, TABLES):
            print(line)
