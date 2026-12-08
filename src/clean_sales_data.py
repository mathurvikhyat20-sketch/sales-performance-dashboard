"""
Industry-grade pandas cleaning, standardization, quarantine, and Star-Schema builder
for the Sales Performance Dashboard (Retail & E-Commerce).

Usage:
    uv run python src/clean_sales_data.py
    uv run python src/clean_sales_data.py --input data/raw/retail_sales_raw.csv
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

STATE_TO_REGION: dict[str, str] = {
    "Illinois": "North",
    "Michigan": "North",
    "Minnesota": "North",
    "Ohio": "North",
    "Wisconsin": "North",
    "Indiana": "North",
    "Texas": "South",
    "Florida": "South",
    "Georgia": "South",
    "North Carolina": "South",
    "Virginia": "South",
    "Tennessee": "South",
    "New York": "East",
    "Massachusetts": "East",
    "Pennsylvania": "East",
    "New Jersey": "East",
    "Connecticut": "East",
    "Maryland": "East",
    "California": "West",
    "Washington": "West",
    "Colorado": "West",
    "Arizona": "West",
    "Oregon": "West",
    "Nevada": "West",
}

CHANNEL_CANONICAL: dict[str, str] = {
    "e-commerce": "E-Commerce",
    "ecommerce": "E-Commerce",
    "retail store": "Retail Store",
    "retail": "Retail Store",
    "mobile app": "Mobile App",
    "mobile": "Mobile App",
}

CHANNEL_GROUPS: dict[str, str] = {
    "E-Commerce": "Digital",
    "Mobile App": "Digital",
    "Retail Store": "Physical",
}

DATE_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d",
    "%d-%m-%Y",
    "%m/%d/%Y",
    "%Y.%m.%d",
    "%Y/%m/%d",
    "%b %d, %Y",
)

REQUIRED_COLUMNS: tuple[str, ...] = (
    "Order_ID",
    "Order_Date",
    "Ship_Date",
    "Sales_Channel",
    "Customer_ID",
    "Customer_Name",
    "Segment",
    "Country",
    "Region",
    "State",
    "City",
    "Product_ID",
    "Product_Name",
    "Category",
    "Sub_Category",
    "Unit_Price",
    "Quantity",
    "Discount",
    "Sales",
    "Profit",
)


def parse_currency_number(raw_val: Any) -> tuple[float | None, bool]:
    """
    Parse a numeric or currency-formatted string (e.g., '$1,250.50', 'USD 320.25').
    Returns (parsed_float_or_None, was_format_recovered).
    """
    if pd.isna(raw_val):
        return None, False
    s = str(raw_val).strip()
    if not s or s.lower() in {"nan", "null", "none", "n/a", "na", "tbd", "error", "err_val", "--", "?"}:
        return None, False

    had_formatting = bool(re.search(r"[,$A-Za-z]", s) or str(raw_val) != s)
    cleaned = re.sub(r"(?i)usd", "", s)
    cleaned = cleaned.replace("$", "").replace(",", "").strip()

    try:
        val = float(cleaned)
        if np.isnan(val) or np.isinf(val):
            return None, False
        return round(val, 2), had_formatting
    except ValueError:
        return None, False


def parse_flexible_date(raw_val: Any) -> tuple[pd.Timestamp | None, bool]:
    """
    Parse dates across multiple formats and standardize to pandas Timestamp.
    Returns (Timestamp_or_None, was_non_iso_format_recovered).
    """
    if pd.isna(raw_val):
        return None, False
    s = str(raw_val).strip()
    if not s:
        return None, False

    for idx, fmt in enumerate(DATE_FORMATS):
        try:
            dt = datetime.strptime(s, fmt)
            return pd.Timestamp(dt.date()), idx != 0
        except ValueError:
            continue
    return None, False


def canonicalize_channel(val: Any) -> str:
    if pd.isna(val) or not str(val).strip():
        return "E-Commerce"
    raw = " ".join(str(val).strip().split())
    return CHANNEL_CANONICAL.get(raw.lower(), raw.title())


def canonicalize_text(val: Any, default: str = "") -> str:
    if pd.isna(val) or not str(val).strip():
        return default
    return " ".join(str(val).strip().split()).title()


def build_star_schema(clean_df: pd.DataFrame, cleaned_dir: Path) -> dict[str, int]:
    """Build normalized Star Schema dimension and fact CSVs from the cleaned dataset."""
    cleaned_dir.mkdir(parents=True, exist_ok=True)

    # 1. DIM_DATE: contiguous calendar spanning min(Order_Date) to max(Ship_Date)
    min_dt = clean_df["Order_Date"].min()
    max_dt = max(clean_df["Order_Date"].max(), clean_df["Ship_Date"].max())
    all_dates = pd.date_range(start=min_dt, end=max_dt, freq="D")

    dim_date = pd.DataFrame({
        "date_key": all_dates.strftime("%Y%m%d").astype(int),
        "full_date": all_dates.strftime("%Y-%m-%d"),
        "year_num": all_dates.year,
        "quarter_num": all_dates.quarter,
        "year_quarter": [f"{d.year}-Q{d.quarter}" for d in all_dates],
        "month_num": all_dates.month,
        "month_name": all_dates.strftime("%B"),
        "month_short": all_dates.strftime("%b"),
        "year_month": all_dates.strftime("%Y-%m"),
        "day_of_month": all_dates.day,
        "day_name": all_dates.strftime("%A"),
        "is_weekend": np.where(all_dates.day_of_week >= 5, "Y", "N"),
    })
    dim_date.to_csv(cleaned_dir / "dim_date.csv", index=False)

    # 2. DIM_CUSTOMER
    dim_customer = (
        clean_df[["Customer_ID", "Customer_Name", "Segment"]]
        .drop_duplicates(subset=["Customer_ID"])
        .sort_values("Customer_ID")
        .reset_index(drop=True)
    )
    dim_customer.insert(0, "customer_key", range(1, len(dim_customer) + 1))
    dim_customer = dim_customer.rename(columns={
        "Customer_ID": "customer_id",
        "Customer_Name": "customer_name",
        "Segment": "segment",
    })
    dim_customer.to_csv(cleaned_dir / "dim_customer.csv", index=False)

    # 3. DIM_PRODUCT
    dim_product = (
        clean_df[["Product_ID", "Product_Name", "Category", "Sub_Category", "Unit_Price"]]
        .drop_duplicates(subset=["Product_ID"])
        .sort_values("Product_ID")
        .reset_index(drop=True)
    )
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))
    dim_product = dim_product.rename(columns={
        "Product_ID": "product_id",
        "Product_Name": "product_name",
        "Category": "category",
        "Sub_Category": "sub_category",
        "Unit_Price": "list_unit_price",
    })
    dim_product.to_csv(cleaned_dir / "dim_product.csv", index=False)

    # 4. DIM_GEOGRAPHY
    dim_geography = (
        clean_df[["Country", "Region", "State", "City"]]
        .drop_duplicates()
        .sort_values(["Country", "Region", "State", "City"])
        .reset_index(drop=True)
    )
    dim_geography.insert(0, "geography_key", range(1, len(dim_geography) + 1))
    dim_geography = dim_geography.rename(columns={
        "Country": "country",
        "Region": "region",
        "State": "state",
        "City": "city",
    })
    dim_geography.to_csv(cleaned_dir / "dim_geography.csv", index=False)

    # 5. DIM_CHANNEL
    dim_channel = (
        clean_df[["Sales_Channel"]]
        .drop_duplicates()
        .sort_values("Sales_Channel")
        .reset_index(drop=True)
    )
    dim_channel.insert(0, "channel_key", range(1, len(dim_channel) + 1))
    dim_channel = dim_channel.rename(columns={"Sales_Channel": "channel_name"})
    dim_channel["channel_group"] = dim_channel["channel_name"].map(
        lambda x: CHANNEL_GROUPS.get(x, "Other")
    )
    dim_channel.to_csv(cleaned_dir / "dim_channel.csv", index=False)

    # 6. FACT_SALES
    fact = clean_df.copy()
    fact["date_key"] = fact["Order_Date"].dt.strftime("%Y%m%d").astype(int)
    fact["ship_date_key"] = fact["Ship_Date"].dt.strftime("%Y%m%d").astype(int)

    fact = fact.merge(
        dim_customer[["customer_key", "customer_id"]],
        left_on="Customer_ID",
        right_on="customer_id",
        how="left",
    )
    fact = fact.merge(
        dim_product[["product_key", "product_id"]],
        left_on="Product_ID",
        right_on="product_id",
        how="left",
    )
    fact = fact.merge(
        dim_geography[["geography_key", "country", "region", "state", "city"]],
        left_on=["Country", "Region", "State", "City"],
        right_on=["country", "region", "state", "city"],
        how="left",
    )
    fact = fact.merge(
        dim_channel[["channel_key", "channel_name"]],
        left_on="Sales_Channel",
        right_on="channel_name",
        how="left",
    )

    fact_out = pd.DataFrame({
        "sales_key": range(1, len(fact) + 1),
        "order_id": fact["Order_ID"],
        "date_key": fact["date_key"],
        "ship_date_key": fact["ship_date_key"],
        "customer_key": fact["customer_key"].astype(int),
        "product_key": fact["product_key"].astype(int),
        "geography_key": fact["geography_key"].astype(int),
        "channel_key": fact["channel_key"].astype(int),
        "unit_price": fact["Unit_Price"].round(2),
        "quantity": fact["Quantity"].astype(int),
        "discount_rate": fact["Discount"].round(4),
        "sales_amount": fact["Sales"].round(2),
        "profit_amount": fact["Profit"].round(2),
    })
    fact_out.to_csv(cleaned_dir / "fact_sales.csv", index=False)

    # Also save flat cleaned CSV with ISO string dates for audit & Excel/BI inspection
    flat_out = clean_df.copy()
    flat_out["Order_Date"] = flat_out["Order_Date"].dt.strftime("%Y-%m-%d")
    flat_out["Ship_Date"] = flat_out["Ship_Date"].dt.strftime("%Y-%m-%d")
    flat_out.to_csv(cleaned_dir / "sales_cleaned_flat.csv", index=False)

    return {
        "dim_date_rows": len(dim_date),
        "dim_customer_rows": len(dim_customer),
        "dim_product_rows": len(dim_product),
        "dim_geography_rows": len(dim_geography),
        "dim_channel_rows": len(dim_channel),
        "fact_sales_rows": len(fact_out),
    }


def write_data_quality_report(metrics: dict[str, Any], report_path: Path) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    quarantine_breakdown = metrics["quarantine_reason_counts"]
    lines = [
        "# Data Quality Report — Retail & E-Commerce Sales Pipeline",
        "",
        "## 1. Summary Audit Trail",
        "",
        "| Stage / Metric | Row Count | Share of Raw | Notes |",
        "| :--- | ---: | ---: | :--- |",
        f"| **Raw Input Rows (`retail_sales_raw.csv`)** | {metrics['raw_rows']:,} | 100.00% | Initial ingested CSV records |",
        f"| **Quarantined: Exact Duplicates** | {metrics['duplicate_rows']:,} | {metrics['duplicate_rows'] / metrics['raw_rows'] * 100:.2f}% | Deduplicated on `(Order_ID, Product_ID, Order_Date, Sales, Quantity)` |",
        f"| **Quarantined: Unrecoverable Errors** | {metrics['error_quarantined_rows']:,} | {metrics['error_quarantined_rows'] / metrics['raw_rows'] * 100:.2f}% | Null/invalid sales, negative amounts, invalid dates, missing geography |",
        f"| **Cleaned Valid Rows (`fact_sales.csv`)** | {metrics['cleaned_rows']:,} | {metrics['cleaned_rows'] / metrics['raw_rows'] * 100:.2f}% | Reconciled rows loaded to Star Schema |",
        f"| **Row Conservation Check** | {metrics['cleaned_rows'] + metrics['duplicate_rows'] + metrics['error_quarantined_rows']:,} | 100.00% | `Cleaned + Duplicates + Errors == Raw` (`{metrics['row_conservation_passed']}`) |",
        "",
        "## 2. Quarantine Reason Breakdown",
        "",
        "| Quarantine Rule Code | Rejected Rows | Action Taken |",
        "| :--- | ---: | :--- |",
        f"| `DUPLICATE_ROW` | {metrics['duplicate_rows']:,} | Routed to `data/quarantine/quarantined_duplicates.csv` |",
    ]
    for reason, cnt in sorted(quarantine_breakdown.items()):
        lines.append(f"| `{reason}` | {cnt:,} | Routed to `data/quarantine/quarantined_errors.csv` |")

    lines.extend([
        "",
        "## 3. Automated Recoveries & Standardizations (Preserved Data)",
        "",
        "| Remediation Rule | Records Repaired | Outcome |",
        "| :--- | ---: | :--- |",
        f"| Currency / formatted `Sales` strings (`$1,250.50`, `USD ...`, whitespace) | {metrics['recovered_currency_sales']:,} | Stripped symbols & converted to `NUMBER(12,2)` |",
        f"| Non-ISO `Order_Date` formats (`DD-MM-YYYY`, `MM/DD/YYYY`, `YYYY.MM.DD`) | {metrics['recovered_date_formats']:,} | Normalized to ISO `YYYY-MM-DD` |",
        f"| Whitespace / casing drift (`Region`, `Sales_Channel`) | {metrics['standardized_text_rows']:,} | Normalized to canonical Title Case |",
        f"| Null `Region` imputed from `State` lookup | {metrics['imputed_region_from_state']:,} | Mapped deterministically via `STATE_TO_REGION` |",
        f"| Null `Customer_ID` mapped to sentinel | {metrics['imputed_unknown_customer']:,} | Assigned `CUST-UNKNOWN` in `DIM_CUSTOMER` |",
        "",
        "## 4. Financial & Star Schema Totals",
        "",
        f"- **Cleaned Total Sales:** `${metrics['cleaned_total_sales']:,.2f}`",
        f"- **Cleaned Total Profit:** `${metrics['cleaned_total_profit']:,.2f}`",
        f"- **Overall Profit Margin:** `{metrics['cleaned_profit_margin_pct']:.2f}%`",
        f"- **Distinct Valid Orders:** `{metrics['distinct_orders']:,}`",
        f"- **Total Units Sold:** `{metrics['total_units_sold']:,}`",
        "",
        "### Star Schema Table Row Counts",
        "",
        "| Table | Row Count |",
        "| :--- | ---: |",
    ])
    for tbl, cnt in metrics["star_schema_counts"].items():
        lines.append(f"| `{tbl}` | {cnt:,} |")

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_cleaning_pipeline(
    input_csv: Path,
    cleaned_dir: Path,
    quarantine_dir: Path,
    reports_dir: Path,
) -> dict[str, Any]:
    """Execute end-to-end pandas cleaning, quarantine, and Star Schema generation."""
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(input_csv, dtype=str, keep_default_na=False)
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in raw_df.columns]
    if missing_cols:
        raise ValueError(f"Input CSV missing required columns: {missing_cols}")

    raw_rows = len(raw_df)

    # Track text normalization count before modifying
    region_raw = raw_df["Region"].astype(str)
    channel_raw = raw_df["Sales_Channel"].astype(str)

    # 1) Deduplicate exact duplicate rows first (on stripped raw key fields)
    dedup_subset = ["Order_ID", "Product_ID", "Order_Date", "Sales", "Quantity"]
    dup_mask = raw_df.duplicated(subset=dedup_subset, keep="first")
    duplicates_df = raw_df[dup_mask].copy()
    duplicates_df["quarantine_reason"] = "DUPLICATE_ROW"
    duplicates_df.to_csv(quarantine_dir / "quarantined_duplicates.csv", index=False)

    working = raw_df[~dup_mask].copy().reset_index(drop=True)

    # 2) Row-by-row validation & deterministic recovery
    recovered_currency_sales = 0
    recovered_date_formats = 0
    standardized_text_rows = 0
    imputed_region_from_state = 0
    imputed_unknown_customer = 0

    clean_records: list[dict[str, Any]] = []
    error_records: list[dict[str, Any]] = []
    quarantine_reason_counts: dict[str, int] = {}

    def quarantine(row_dict: dict[str, Any], reason: str) -> None:
        r = dict(row_dict)
        r["quarantine_reason"] = reason
        error_records.append(r)
        quarantine_reason_counts[reason] = quarantine_reason_counts.get(reason, 0) + 1

    for row in working.to_dict(orient="records"):
        # Parse Sales
        sales_val, sales_recovered = parse_currency_number(row["Sales"])
        if sales_val is None:
            quarantine(row, "ERR_INVALID_OR_NULL_SALES")
            continue

        # Parse Quantity
        qty_val, _ = parse_currency_number(row["Quantity"])
        if qty_val is None:
            quarantine(row, "ERR_INVALID_OR_NULL_QUANTITY")
            continue
        qty_int = int(round(qty_val))

        # Check negative or zero Sales / Quantity
        if sales_val <= 0 or qty_int <= 0:
            quarantine(row, "ERR_NEGATIVE_AMOUNT")
            continue

        # Parse Order_Date
        order_dt, date_recovered = parse_flexible_date(row["Order_Date"])
        if order_dt is None:
            quarantine(row, "ERR_INVALID_DATE")
            continue

        # Parse Ship_Date (fallback to Order_Date + 2 days if missing/invalid)
        ship_dt, _ = parse_flexible_date(row["Ship_Date"])
        if ship_dt is None or ship_dt < order_dt:
            ship_dt = order_dt + pd.Timedelta(days=2)

        # Geography check & recovery
        state_clean = canonicalize_text(row["State"], default="")
        city_clean = canonicalize_text(row["City"], default="Unknown")
        country_clean = canonicalize_text(row["Country"], default="United States")
        region_raw_val = str(row["Region"]).strip()
        region_clean = canonicalize_text(region_raw_val, default="")

        if not region_clean:
            if state_clean in STATE_TO_REGION:
                region_clean = STATE_TO_REGION[state_clean]
                imputed_region_from_state += 1
            else:
                quarantine(row, "ERR_MISSING_GEOGRAPHY")
                continue

        # Channel & text standardization tracking
        channel_clean = canonicalize_channel(row["Sales_Channel"])
        if str(row["Region"]) != region_clean or str(row["Sales_Channel"]) != channel_clean:
            standardized_text_rows += 1

        if sales_recovered:
            recovered_currency_sales += 1
        if date_recovered:
            recovered_date_formats += 1

        # Customer null handling
        cust_id = str(row["Customer_ID"]).strip()
        cust_name = canonicalize_text(row["Customer_Name"], default="")
        segment = canonicalize_text(row["Segment"], default="Consumer")
        if not cust_id:
            cust_id = "CUST-UNKNOWN"
            cust_name = "Unknown Customer"
            imputed_unknown_customer += 1
        elif not cust_name:
            cust_name = f"Customer {cust_id}"

        # Remaining numeric fields
        unit_price, _ = parse_currency_number(row["Unit_Price"])
        if unit_price is None or unit_price <= 0:
            unit_price = round(sales_val / qty_int, 2)

        discount, _ = parse_currency_number(row["Discount"])
        if discount is None or discount < 0 or discount > 1:
            discount = 0.0

        profit, _ = parse_currency_number(row["Profit"])
        if profit is None:
            profit = round(sales_val * 0.25, 2)

        clean_records.append({
            "Order_ID": str(row["Order_ID"]).strip(),
            "Order_Date": order_dt,
            "Ship_Date": ship_dt,
            "Sales_Channel": channel_clean,
            "Customer_ID": cust_id,
            "Customer_Name": cust_name,
            "Segment": segment,
            "Country": country_clean,
            "Region": region_clean,
            "State": state_clean or "Unknown",
            "City": city_clean,
            "Product_ID": str(row["Product_ID"]).strip(),
            "Product_Name": str(row["Product_Name"]).strip(),
            "Category": canonicalize_text(row["Category"], default="Uncategorized"),
            "Sub_Category": canonicalize_text(row["Sub_Category"], default="General"),
            "Unit_Price": round(unit_price, 2),
            "Quantity": qty_int,
            "Discount": round(discount, 4),
            "Sales": round(sales_val, 2),
            "Profit": round(profit, 2),
        })

    errors_df = pd.DataFrame(error_records)
    errors_df.to_csv(quarantine_dir / "quarantined_errors.csv", index=False)

    clean_df = pd.DataFrame(clean_records)
    star_counts = build_star_schema(clean_df, cleaned_dir)

    cleaned_total_sales = round(float(clean_df["Sales"].sum()), 2)
    cleaned_total_profit = round(float(clean_df["Profit"].sum()), 2)

    metrics: dict[str, Any] = {
        "raw_rows": raw_rows,
        "duplicate_rows": len(duplicates_df),
        "error_quarantined_rows": len(errors_df),
        "cleaned_rows": len(clean_df),
        "row_conservation_passed": (len(clean_df) + len(duplicates_df) + len(errors_df) == raw_rows),
        "quarantine_reason_counts": quarantine_reason_counts,
        "recovered_currency_sales": recovered_currency_sales,
        "recovered_date_formats": recovered_date_formats,
        "standardized_text_rows": standardized_text_rows,
        "imputed_region_from_state": imputed_region_from_state,
        "imputed_unknown_customer": imputed_unknown_customer,
        "cleaned_total_sales": cleaned_total_sales,
        "cleaned_total_profit": cleaned_total_profit,
        "cleaned_profit_margin_pct": round(cleaned_total_profit / cleaned_total_sales * 100, 2) if cleaned_total_sales else 0.0,
        "distinct_orders": int(clean_df["Order_ID"].nunique()),
        "total_units_sold": int(clean_df["Quantity"].sum()),
        "star_schema_counts": star_counts,
    }

    (reports_dir / "dq_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    write_data_quality_report(metrics, reports_dir / "data_quality_report.md")
    return metrics


def main() -> None:
    base = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Clean retail sales CSV and build Star Schema tables.")
    parser.add_argument("--input", type=Path, default=base / "data" / "raw" / "retail_sales_raw.csv")
    parser.add_argument("--cleaned-dir", type=Path, default=base / "data" / "cleaned")
    parser.add_argument("--quarantine-dir", type=Path, default=base / "data" / "quarantine")
    parser.add_argument("--reports-dir", type=Path, default=base / "reports")
    args = parser.parse_args()

    metrics = run_cleaning_pipeline(args.input, args.cleaned_dir, args.quarantine_dir, args.reports_dir)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
