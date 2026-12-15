"""
Bulk load cleaned Star Schema CSVs into Oracle Database using python-oracledb.
Also logs the loaded row count and Total Sales into ETL_RECONCILIATION_LOG.

Prerequisites (when running against an Oracle instance):
    uv add oracledb
    uv run python sql/load/oracle_bulk_loader.py --dsn "//localhost:1521/XEPDB1" --user sales_dw
"""

from __future__ import annotations

import argparse
import csv
import getpass
from pathlib import Path


TABLE_LOAD_ORDER: list[tuple[str, str, list[str]]] = [
    (
        "dim_date",
        "dim_date.csv",
        [
            "date_key", "full_date", "year_num", "quarter_num", "year_quarter",
            "month_num", "month_name", "month_short", "year_month",
            "day_of_month", "day_name", "is_weekend",
        ],
    ),
    (
        "dim_customer",
        "dim_customer.csv",
        ["customer_key", "customer_id", "gender", "age", "age_group", "income"],
    ),
    (
        "dim_product",
        "dim_product.csv",
        ["product_key", "product_id", "product_name", "category", "avg_unit_price"],
    ),
    (
        "dim_geography",
        "dim_geography.csv",
        ["geography_key", "country", "region", "state", "city"],
    ),
    (
        "dim_channel",
        "dim_channel.csv",
        ["channel_key", "delivery_mode", "payment_method", "customer_segment"],
    ),
    (
        "fact_sales",
        "fact_sales.csv",
        [
            "sales_key", "transaction_id", "date_key", "delivery_date_key",
            "customer_key", "product_key", "geography_key", "channel_key",
            "unit_price", "quantity", "discount_rate", "sales_amount",
            "cost_amount", "profit_amount", "customer_rating",
            "satisfaction_level", "is_returned",
        ],
    ),
]


def load_to_oracle(cleaned_dir: Path, dsn: str, user: str, password: str) -> None:
    try:
        import oracledb  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "python-oracledb is required to connect to Oracle. Install with: uv add oracledb"
        ) from exc

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        cur = conn.cursor()

        for table, _, _ in reversed(TABLE_LOAD_ORDER):
            cur.execute(f"DELETE FROM {table}")

        for table, filename, cols in TABLE_LOAD_ORDER:
            csv_path = cleaned_dir / filename
            with csv_path.open("r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                rows = [tuple(row[c] for c in cols) for row in reader]

            if table == "dim_date":
                placeholders = ", ".join(
                    f"TO_DATE(:{i + 1}, 'YYYY-MM-DD')" if col == "full_date" else f":{i + 1}"
                    for i, col in enumerate(cols)
                )
            else:
                placeholders = ", ".join(f":{i + 1}" for i in range(len(cols)))

            sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders})"
            cur.executemany(sql, rows, batcherrors=False)
            print(f"Loaded {len(rows):,} rows into {table.upper()}")

        cur.execute(
            """
            INSERT INTO etl_reconciliation_log (source_layer, row_count, total_sales, total_profit, status)
            SELECT 'ORACLE_FACT_SALES', COUNT(*), ROUND(SUM(sales_amount), 2), ROUND(SUM(profit_amount), 2), 'LOADED'
            FROM fact_sales
            """
        )
        conn.commit()
        print("Oracle Star Schema load & reconciliation audit commit complete.")


def main() -> None:
    base = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Bulk load cleaned Star Schema CSVs to Oracle.")
    parser.add_argument("--cleaned-dir", type=Path, default=base / "data" / "cleaned")
    parser.add_argument("--dsn", required=True, help="Oracle DSN, e.g. //localhost:1521/XEPDB1")
    parser.add_argument("--user", required=True, help="Oracle username")
    parser.add_argument("--password", default=None, help="Oracle password (prompted if omitted)")
    args = parser.parse_args()

    pwd = args.password or getpass.getpass(f"Password for {args.user}@{args.dsn}: ")
    load_to_oracle(args.cleaned_dir, args.dsn, args.user, pwd)


if __name__ == "__main__":
    main()
