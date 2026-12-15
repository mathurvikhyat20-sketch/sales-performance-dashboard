"""
Industry-grade pandas cleaning, standardization, quarantine, and Star-Schema builder
for the Sales Performance Dashboard using retail_customer_sales_dataset.csv.

Usage:
    uv run python src/clean_sales_data.py
    uv run python src/clean_sales_data.py --input data/raw/retail_customer_sales_dataset.csv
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

REGION_TYPO_MAP: dict[str, str] = {
    "east": "East",
    "west": "West",
    "north": "North",
    "nort": "North",
    "south": "South",
    "sth": "South",
}

GENDER_MAP: dict[str, str] = {
    "male": "Male",
    "m": "Male",
    "female": "Female",
    "f": "Female",
}

STATE_TO_REGION: dict[str, str] = {
    "Gujarat": "West",
    "Goa": "West",
    "Maharashtra": "West",
    "Rajasthan": "West",
    "Haryana": "North",
    "Punjab": "North",
    "Delhi": "North",
    "Uttar Pradesh": "North",
    "Jharkhand": "East",
    "Bihar": "East",
    "Odisha": "East",
    "West Bengal": "East",
    "Kerala": "South",
    "Tamil Nadu": "South",
    "Andhra Pradesh": "South",
    "Karnataka": "South",
}

DELIVERY_LEAD_DAYS: dict[str, int] = {
    "Same-Day": 0,
    "Express": 2,
    "Standard": 5,
}

# Ordered carefully: ISO first, text-month second, slash DMY third, dash MDY fourth
DATE_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d",
    "%d-%b-%Y",
    "%d/%m/%Y",
    "%m-%d-%Y",
    "%Y/%m/%d",
)

REQUIRED_COLUMNS: tuple[str, ...] = (
    "Transaction_ID",
    "Customer_ID",
    "Order_Date",
    "Delivery_Date",
    "Age",
    "Gender",
    "Income",
    "Region",
    "State",
    "City",
    "Customer_Segment",
    "Product_Category",
    "Product",
    "Quantity",
    "Unit_Price",
    "Discount",
    "Sales",
    "Cost",
    "Profit",
    "Payment_Method",
    "Delivery_Mode",
    "Customer_Rating",
    "Satisfaction_Level",
    "Returned",
)


def parse_currency_number(raw_val: Any) -> tuple[float | None, bool]:
    """Parse numeric or currency-formatted string; return (float_or_None, was_recovered)."""
    if pd.isna(raw_val):
        return None, False
    s = str(raw_val).strip()
    if not s or s.lower() in {"nan", "null", "none", "n/a", "na", "tbd", "error", "--", "?"}:
        return None, False

    had_formatting = bool(re.search(r"[,$₹A-Za-z]", s) or str(raw_val) != s)
    cleaned = re.sub(r"(?i)(usd|inr|rs\.?)", "", s)
    cleaned = cleaned.replace("$", "").replace("₹", "").replace(",", "").strip()
    try:
        val = float(cleaned)
        if np.isnan(val) or np.isinf(val):
            return None, False
        return val, had_formatting
    except ValueError:
        return None, False


def parse_flexible_date(raw_val: Any) -> tuple[pd.Timestamp | None, bool]:
    """Parse ISO and mixed retail dates deterministically; return (Timestamp, was_non_iso)."""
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


def canonicalize_region(raw_val: Any, state_val: str = "") -> tuple[str | None, bool]:
    s = "" if pd.isna(raw_val) else " ".join(str(raw_val).strip().split())
    if not s:
        if state_val in STATE_TO_REGION:
            return STATE_TO_REGION[state_val], True
        return None, False
    canon = REGION_TYPO_MAP.get(s.lower(), s.title())
    return canon, canon != str(raw_val)


def canonicalize_gender(raw_val: Any) -> tuple[str, bool]:
    s = "" if pd.isna(raw_val) else " ".join(str(raw_val).strip().split())
    if not s:
        return "Unknown", True
    canon = GENDER_MAP.get(s.lower(), s.title())
    return canon, canon != str(raw_val)


def age_to_group(age_val: float) -> str:
    if age_val <= 25:
        return "18-25"
    if age_val <= 35:
        return "26-35"
    if age_val <= 45:
        return "36-45"
    if age_val <= 55:
        return "46-55"
    return "56+"


def build_star_schema(clean_df: pd.DataFrame, cleaned_dir: Path) -> dict[str, int]:
    """Build normalized Star Schema CSVs from the cleaned transactional dataset."""
    cleaned_dir.mkdir(parents=True, exist_ok=True)

    # 1. DIM_DATE
    min_dt = clean_df["Order_Date"].min()
    max_dt = max(clean_df["Order_Date"].max(), clean_df["Delivery_Date"].max())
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

    # 2. DIM_CUSTOMER (1 row per Customer_ID)
    dim_customer = (
        clean_df.groupby("Customer_ID", as_index=False)
        .agg(
            gender=("Gender", "first"),
            age=("Age", "median"),
            income=("Income", "median"),
        )
        .sort_values("Customer_ID")
        .reset_index(drop=True)
    )
    dim_customer["age"] = dim_customer["age"].round(0).astype(int)
    dim_customer["age_group"] = dim_customer["age"].map(age_to_group)
    dim_customer["income"] = dim_customer["income"].round(2)
    dim_customer.insert(0, "customer_key", range(1, len(dim_customer) + 1))
    dim_customer = dim_customer.rename(columns={"Customer_ID": "customer_id"})
    dim_customer = dim_customer[["customer_key", "customer_id", "gender", "age", "age_group", "income"]]
    dim_customer.to_csv(cleaned_dir / "dim_customer.csv", index=False)

    # 3. DIM_PRODUCT (deterministic PROD-001..PROD-025)
    dim_product = (
        clean_df.groupby(["Product", "Product_Category"], as_index=False)
        .agg(avg_unit_price=("Unit_Price", "mean"))
        .sort_values(["Product_Category", "Product"])
        .reset_index(drop=True)
    )
    dim_product["avg_unit_price"] = dim_product["avg_unit_price"].round(2)
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))
    dim_product.insert(1, "product_id", [f"PROD-{i:03d}" for i in range(1, len(dim_product) + 1)])
    dim_product = dim_product.rename(columns={
        "Product": "product_name",
        "Product_Category": "category",
    })
    dim_product.to_csv(cleaned_dir / "dim_product.csv", index=False)

    # 4. DIM_GEOGRAPHY
    dim_geography = (
        clean_df[["Region", "State", "City"]]
        .drop_duplicates()
        .sort_values(["Region", "State", "City"])
        .reset_index(drop=True)
    )
    dim_geography.insert(0, "geography_key", range(1, len(dim_geography) + 1))
    dim_geography.insert(1, "country", "India")
    dim_geography = dim_geography.rename(columns={
        "Region": "region",
        "State": "state",
        "City": "city",
    })
    dim_geography.to_csv(cleaned_dir / "dim_geography.csv", index=False)

    # 5. DIM_CHANNEL (Delivery_Mode x Payment_Method x Customer_Segment)
    dim_channel = (
        clean_df[["Delivery_Mode", "Payment_Method", "Customer_Segment"]]
        .drop_duplicates()
        .sort_values(["Customer_Segment", "Delivery_Mode", "Payment_Method"])
        .reset_index(drop=True)
    )
    dim_channel.insert(0, "channel_key", range(1, len(dim_channel) + 1))
    dim_channel = dim_channel.rename(columns={
        "Delivery_Mode": "delivery_mode",
        "Payment_Method": "payment_method",
        "Customer_Segment": "customer_segment",
    })
    dim_channel.to_csv(cleaned_dir / "dim_channel.csv", index=False)

    # 6. FACT_SALES
    fact = clean_df.copy()
    fact["date_key"] = fact["Order_Date"].dt.strftime("%Y%m%d").astype(int)
    fact["delivery_date_key"] = fact["Delivery_Date"].dt.strftime("%Y%m%d").astype(int)

    fact = fact.merge(dim_customer[["customer_key", "customer_id"]], left_on="Customer_ID", right_on="customer_id", how="left")
    fact = fact.merge(dim_product[["product_key", "product_id", "product_name", "category"]], left_on=["Product", "Product_Category"], right_on=["product_name", "category"], how="left")
    fact = fact.merge(dim_geography[["geography_key", "region", "state", "city"]], left_on=["Region", "State", "City"], right_on=["region", "state", "city"], how="left")
    fact = fact.merge(dim_channel, left_on=["Delivery_Mode", "Payment_Method", "Customer_Segment"], right_on=["delivery_mode", "payment_method", "customer_segment"], how="left")

    fact_out = pd.DataFrame({
        "sales_key": range(1, len(fact) + 1),
        "transaction_id": fact["Transaction_ID"],
        "date_key": fact["date_key"],
        "delivery_date_key": fact["delivery_date_key"],
        "customer_key": fact["customer_key"].astype(int),
        "product_key": fact["product_key"].astype(int),
        "geography_key": fact["geography_key"].astype(int),
        "channel_key": fact["channel_key"].astype(int),
        "unit_price": fact["Unit_Price"].round(2),
        "quantity": fact["Quantity"].astype(int),
        "discount_rate": fact["Discount"].round(4),
        "sales_amount": fact["Sales"].round(2),
        "cost_amount": fact["Cost"].round(2),
        "profit_amount": fact["Profit"].round(2),
        "customer_rating": fact["Customer_Rating"].round(1),
        "satisfaction_level": fact["Satisfaction_Level"],
        "is_returned": np.where(fact["Returned"] == "Yes", "Y", "N"),
    })
    fact_out.to_csv(cleaned_dir / "fact_sales.csv", index=False)

    # Flat cleaned export for direct inspection and sample proof
    flat = clean_df.copy()
    flat = flat.merge(dim_product[["product_id", "product_name", "category"]], left_on=["Product", "Product_Category"], right_on=["product_name", "category"], how="left")
    flat["Product_ID"] = flat["product_id"]
    flat = flat.drop(columns=["product_id", "product_name", "category"])
    flat["Order_Date"] = flat["Order_Date"].dt.strftime("%Y-%m-%d")
    flat["Delivery_Date"] = flat["Delivery_Date"].dt.strftime("%Y-%m-%d")
    flat.to_csv(cleaned_dir / "sales_cleaned_flat.csv", index=False)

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
    lines = [
        "# Data Quality Report — Retail Customer & Sales Dataset",
        "",
        "## 1. Summary Audit Trail",
        "",
        "| Stage / Metric | Row Count | Share of Raw | Notes |",
        "| :--- | ---: | ---: | :--- |",
        f"| **Raw Input Rows (`retail_customer_sales_dataset.csv`)** | {metrics['raw_rows']:,} | 100.00% | Initial ingested CSV records (24 columns) |",
        f"| **Quarantined: Duplicate `Transaction_ID` Rows** | {metrics['duplicate_rows']:,} | {metrics['duplicate_rows'] / metrics['raw_rows'] * 100:.2f}% | Deduplicated after date/casing normalization (exact + format-variant dupes) |",
        f"| **Quarantined: Unrecoverable Errors** | {metrics['error_quarantined_rows']:,} | {metrics['error_quarantined_rows'] / metrics['raw_rows'] * 100:.2f}% | Missing/negative core financial amounts or corrupt order dates |",
        f"| **Cleaned Valid Rows (`fact_sales.csv`)** | {metrics['cleaned_rows']:,} | {metrics['cleaned_rows'] / metrics['raw_rows'] * 100:.2f}% | Reconciled rows loaded to Star Schema |",
        f"| **Row Conservation Check** | {metrics['cleaned_rows'] + metrics['duplicate_rows'] + metrics['error_quarantined_rows']:,} | 100.00% | `Cleaned + Duplicates + Errors == Raw` (`{metrics['row_conservation_passed']}`) |",
        "",
        "## 2. Automated Remediations & Standardizations",
        "",
        "| Anomaly / Defect Type | Records Repaired | Resolution Policy |",
        "| :--- | ---: | :--- |",
        f"| Non-ISO `Order_Date` formats (`DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`) | {metrics['recovered_order_dates']:,} | Parsed deterministically and standardized to ISO `YYYY-MM-DD` |",
        f"| Non-ISO `Delivery_Date` formats | {metrics['recovered_delivery_dates']:,} | Standardized to ISO `YYYY-MM-DD` |",
        f"| Missing or out-of-order `Delivery_Date` (`< Order_Date`) | {metrics['imputed_delivery_dates']:,} | Imputed using `Delivery_Mode` SLA lead days (`Same-Day=0`, `Express=2`, `Standard=5`) |",
        f"| `Region` typos & casing drift (`Sth`, `Nort`, `east`, `WEST`, `north`) | {metrics['standardized_region_rows']:,} | Corrected typos and normalized to Title Case (`North`, `South`, `East`, `West`) |",
        f"| `Gender` casing & abbreviation drift (`M`, `F`, `male`, `FEMALE`) | {metrics['standardized_gender_rows']:,} | Standardized to canonical `Male` / `Female` |",
        f"| Blank or invalid `Discount` (`< 0` or `> 1`) | {metrics['remediated_discounts']:,} | Back-calculated deterministically from `1 - Sales / (Quantity * Unit_Price)` |",
        f"| Blank or outlier `Age` (`< 15` or `> 100`, e.g., `-12`, `999`) | {metrics['remediated_ages']:,} | Imputed from valid customer profile or median customer age |",
        f"| Blank `Income` values | {metrics['remediated_incomes']:,} | Imputed from valid customer profile or median income |",
        f"| Blank `Customer_Rating` / `Satisfaction_Level` | {metrics['remediated_ratings_or_satisfaction']:,} | Imputed with median rating / derived satisfaction tier |",
        "",
        "## 3. Financial & Star Schema Totals",
        "",
        f"- **Cleaned Total Sales:** `INR {metrics['cleaned_total_sales']:,.2f}`",
        f"- **Cleaned Total Cost:** `INR {metrics['cleaned_total_cost']:,.2f}`",
        f"- **Cleaned Total Profit:** `INR {metrics['cleaned_total_profit']:,.2f}`",
        f"- **Overall Profit Margin:** `{metrics['cleaned_profit_margin_pct']:.2f}%`",
        f"- **Distinct Valid Transactions:** `{metrics['distinct_orders']:,}`",
        f"- **Total Units Sold:** `{metrics['total_units_sold']:,}`",
        f"- **Returned Transactions (`Returned = Yes`):** `{metrics['returned_count']:,}` (`{metrics['returned_pct']:.2f}%`)",
        "",
        "### Star Schema Table Row Counts",
        "",
        "| Table | Row Count |",
        "| :--- | ---: |",
    ]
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

    # Counters
    recovered_order_dates = 0
    recovered_delivery_dates = 0
    standardized_region_rows = 0
    standardized_gender_rows = 0
    remediated_discounts = 0
    remediated_ages = 0
    remediated_incomes = 0
    remediated_ratings_or_satisfaction = 0
    imputed_delivery_dates = 0

    parsed_rows: list[dict[str, Any]] = []
    error_records: list[dict[str, Any]] = []
    remediated_log: list[dict[str, Any]] = []
    quarantine_reason_counts: dict[str, int] = {}

    def quarantine_err(row_dict: dict[str, Any], reason: str) -> None:
        r = dict(row_dict)
        r["quarantine_reason"] = reason
        error_records.append(r)
        quarantine_reason_counts[reason] = quarantine_reason_counts.get(reason, 0) + 1

    # Pass 1: parse core fields & dates before deduplicating so format-shifted dupes are caught
    for row in raw_df.to_dict(orient="records"):
        txn_id = str(row["Transaction_ID"]).strip()
        cust_id = str(row["Customer_ID"]).strip()
        if not txn_id:
            quarantine_err(row, "ERR_MISSING_TRANSACTION_ID")
            continue

        sales_val, _ = parse_currency_number(row["Sales"])
        cost_val, _ = parse_currency_number(row["Cost"])
        profit_val, _ = parse_currency_number(row["Profit"])
        unit_price_val, _ = parse_currency_number(row["Unit_Price"])
        qty_val, _ = parse_currency_number(row["Quantity"])

        if sales_val is None or qty_val is None or unit_price_val is None:
            quarantine_err(row, "ERR_INVALID_OR_NULL_SALES")
            continue
        qty_int = int(round(qty_val))
        if sales_val <= 0 or qty_int <= 0 or unit_price_val <= 0:
            quarantine_err(row, "ERR_NEGATIVE_AMOUNT")
            continue

        order_dt, order_recovered = parse_flexible_date(row["Order_Date"])
        if order_dt is None:
            quarantine_err(row, "ERR_INVALID_DATE")
            continue
        if order_recovered:
            recovered_order_dates += 1

        delivery_dt, deliv_recovered = parse_flexible_date(row["Delivery_Date"])
        if deliv_recovered:
            recovered_delivery_dates += 1

        state_clean = " ".join(str(row["State"]).strip().split())
        city_clean = " ".join(str(row["City"]).strip().split())
        region_clean, reg_changed = canonicalize_region(row["Region"], state_clean)
        if region_clean is None:
            quarantine_err(row, "ERR_MISSING_GEOGRAPHY")
            continue
        if reg_changed:
            standardized_region_rows += 1

        gender_clean, gen_changed = canonicalize_gender(row["Gender"])
        if gen_changed:
            standardized_gender_rows += 1

        # Discount validation & deterministic remediation
        disc_val, _ = parse_currency_number(row["Discount"])
        if disc_val is None or disc_val < 0 or disc_val > 1:
            implied_disc = round(max(0.0, min(0.95, 1.0 - sales_val / (qty_int * unit_price_val))), 2)
            remediated_log.append({
                "Transaction_ID": txn_id,
                "field": "Discount",
                "raw_value": row["Discount"],
                "remediated_value": implied_disc,
                "reason": "BLANK_OR_OUT_OF_RANGE_DISCOUNT",
            })
            disc_val = implied_disc
            remediated_discounts += 1

        age_val, _ = parse_currency_number(row["Age"])
        if age_val is not None and (age_val < 15 or age_val > 100):
            remediated_log.append({
                "Transaction_ID": txn_id,
                "field": "Age",
                "raw_value": row["Age"],
                "remediated_value": "PENDING_MEDIAN",
                "reason": "OUTLIER_AGE",
            })
            age_val = np.nan

        income_val, _ = parse_currency_number(row["Income"])
        rating_val, _ = parse_currency_number(row["Customer_Rating"])
        sat_val = " ".join(str(row["Satisfaction_Level"]).strip().split())

        if cost_val is None:
            cost_val = round(sales_val - (profit_val or 0.0), 2)
        if profit_val is None:
            profit_val = round(sales_val - cost_val, 2)

        parsed_rows.append({
            "Transaction_ID": txn_id,
            "Customer_ID": cust_id or "CUST-UNKNOWN",
            "Order_Date": order_dt,
            "Delivery_Date": delivery_dt,
            "Age": np.nan if age_val is None else float(age_val),
            "Gender": gender_clean,
            "Income": np.nan if income_val is None else float(income_val),
            "Region": region_clean,
            "State": state_clean or "Unknown",
            "City": city_clean or "Unknown",
            "Customer_Segment": " ".join(str(row["Customer_Segment"]).strip().split()) or "Consumer",
            "Product_Category": " ".join(str(row["Product_Category"]).strip().split()),
            "Product": " ".join(str(row["Product"]).strip().split()),
            "Quantity": qty_int,
            "Unit_Price": round(unit_price_val, 2),
            "Discount": round(disc_val, 4),
            "Sales": round(sales_val, 2),
            "Cost": round(cost_val, 2),
            "Profit": round(profit_val, 2),
            "Payment_Method": " ".join(str(row["Payment_Method"]).strip().split()),
            "Delivery_Mode": " ".join(str(row["Delivery_Mode"]).strip().split()),
            "Customer_Rating": np.nan if rating_val is None else float(rating_val),
            "Satisfaction_Level": sat_val,
            "Returned": "Yes" if str(row["Returned"]).strip().lower() == "yes" else "No",
        })

    working_df = pd.DataFrame(parsed_rows)

    # Pass 2: Deduplicate on Transaction_ID (catches both exact & format-shifted duplicates)
    dup_mask = working_df.duplicated(subset=["Transaction_ID"], keep="first")
    duplicates_df = working_df[dup_mask].copy()
    duplicates_df["quarantine_reason"] = "DUPLICATE_TRANSACTION_ID"
    duplicates_df.to_csv(quarantine_dir / "quarantined_duplicates.csv", index=False)

    clean_df = working_df[~dup_mask].copy().reset_index(drop=True)

    # Pass 3: Impute Delivery_Date blanks / < Order_Date
    bad_deliv_mask = clean_df["Delivery_Date"].isna() | (clean_df["Delivery_Date"] < clean_df["Order_Date"])
    imputed_delivery_dates = int(bad_deliv_mask.sum())
    if imputed_delivery_dates > 0:
        lead_days = clean_df.loc[bad_deliv_mask, "Delivery_Mode"].map(lambda m: DELIVERY_LEAD_DAYS.get(m, 4))
        clean_df.loc[bad_deliv_mask, "Delivery_Date"] = (
            clean_df.loc[bad_deliv_mask, "Order_Date"] + pd.to_timedelta(lead_days, unit="D")
        )

    # Pass 4: Customer demographic imputation (same Customer_ID valid mean/median -> global median)
    remediated_ages = int(clean_df["Age"].isna().sum())
    if remediated_ages > 0:
        cust_age_med = clean_df.groupby("Customer_ID")["Age"].transform("median")
        clean_df["Age"] = clean_df["Age"].fillna(cust_age_med).fillna(clean_df["Age"].median())
    clean_df["Age"] = clean_df["Age"].round(0).astype(int)

    remediated_incomes = int(clean_df["Income"].isna().sum())
    if remediated_incomes > 0:
        cust_inc_med = clean_df.groupby("Customer_ID")["Income"].transform("median")
        clean_df["Income"] = clean_df["Income"].fillna(cust_inc_med).fillna(clean_df["Income"].median())
    clean_df["Income"] = clean_df["Income"].round(2)

    # Pass 5: Rating & Satisfaction imputation
    missing_rating = clean_df["Customer_Rating"].isna()
    missing_sat = clean_df["Satisfaction_Level"] == ""
    remediated_ratings_or_satisfaction = int((missing_rating | missing_sat).sum())
    if missing_rating.any():
        clean_df.loc[missing_rating, "Customer_Rating"] = clean_df["Customer_Rating"].median()
    if missing_sat.any():
        clean_df.loc[missing_sat, "Satisfaction_Level"] = np.where(
            clean_df.loc[missing_sat, "Customer_Rating"] >= 4.0,
            "High",
            np.where(clean_df.loc[missing_sat, "Customer_Rating"] >= 3.0, "Medium", "Low"),
        )

    pd.DataFrame(error_records).to_csv(quarantine_dir / "quarantined_errors.csv", index=False)
    pd.DataFrame(remediated_log).to_csv(quarantine_dir / "remediated_anomalies.csv", index=False)

    star_counts = build_star_schema(clean_df, cleaned_dir)

    cleaned_total_sales = round(float(clean_df["Sales"].sum()), 2)
    cleaned_total_cost = round(float(clean_df["Cost"].sum()), 2)
    cleaned_total_profit = round(float(clean_df["Profit"].sum()), 2)
    returned_count = int((clean_df["Returned"] == "Yes").sum())

    metrics: dict[str, Any] = {
        "raw_rows": raw_rows,
        "duplicate_rows": len(duplicates_df),
        "error_quarantined_rows": len(error_records),
        "cleaned_rows": len(clean_df),
        "row_conservation_passed": (len(clean_df) + len(duplicates_df) + len(error_records) == raw_rows),
        "quarantine_reason_counts": quarantine_reason_counts,
        "recovered_order_dates": recovered_order_dates,
        "recovered_delivery_dates": recovered_delivery_dates,
        "imputed_delivery_dates": imputed_delivery_dates,
        "standardized_region_rows": standardized_region_rows,
        "standardized_gender_rows": standardized_gender_rows,
        "remediated_discounts": remediated_discounts,
        "remediated_ages": remediated_ages,
        "remediated_incomes": remediated_incomes,
        "remediated_ratings_or_satisfaction": remediated_ratings_or_satisfaction,
        "cleaned_total_sales": cleaned_total_sales,
        "cleaned_total_cost": cleaned_total_cost,
        "cleaned_total_profit": cleaned_total_profit,
        "cleaned_profit_margin_pct": round(cleaned_total_profit / cleaned_total_sales * 100, 2) if cleaned_total_sales else 0.0,
        "distinct_orders": int(clean_df["Transaction_ID"].nunique()),
        "total_units_sold": int(clean_df["Quantity"].sum()),
        "returned_count": returned_count,
        "returned_pct": round(returned_count / len(clean_df) * 100, 2) if len(clean_df) else 0.0,
        "star_schema_counts": star_counts,
    }

    (reports_dir / "dq_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    write_data_quality_report(metrics, reports_dir / "data_quality_report.md")
    return metrics


def main() -> None:
    base = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Clean retail customer sales CSV and build Star Schema tables.")
    parser.add_argument("--input", type=Path, default=base / "data" / "raw" / "retail_customer_sales_dataset.csv")
    parser.add_argument("--cleaned-dir", type=Path, default=base / "data" / "cleaned")
    parser.add_argument("--quarantine-dir", type=Path, default=base / "data" / "quarantine")
    parser.add_argument("--reports-dir", type=Path, default=base / "reports")
    args = parser.parse_args()

    metrics = run_cleaning_pipeline(args.input, args.cleaned_dir, args.quarantine_dir, args.reports_dir)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
