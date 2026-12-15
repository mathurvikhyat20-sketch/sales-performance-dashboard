"""
Automated verification tests for Sales Performance Dashboard ETL
on retail_customer_sales_dataset.csv + synthetic edge-case unit tests
for nulls, duplicates, negative amounts, data format errors, and region slicer.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.clean_sales_data import (
    canonicalize_gender,
    canonicalize_region,
    parse_currency_number,
    parse_flexible_date,
    run_cleaning_pipeline,
)
from src.reconcile import run_reconciliation

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def pipeline_outputs() -> tuple[dict, dict, Path]:
    cleaned_dir = ROOT / "data" / "cleaned"
    quarantine_dir = ROOT / "data" / "quarantine"
    reports_dir = ROOT / "reports"

    dq = run_cleaning_pipeline(
        ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv",
        cleaned_dir,
        quarantine_dir,
        reports_dir,
    )
    recon = run_reconciliation(cleaned_dir, reports_dir)
    return dq, recon, ROOT


def test_real_dataset_row_conservation_and_duplicates(pipeline_outputs: tuple[dict, dict, Path]) -> None:
    dq, _, root = pipeline_outputs
    dupes = pd.read_csv(root / "data" / "quarantine" / "quarantined_duplicates.csv")
    fact = pd.read_csv(root / "data" / "cleaned" / "fact_sales.csv")

    assert dq["raw_rows"] == 7084
    assert dq["duplicate_rows"] == 84
    assert dq["cleaned_rows"] == 7000
    assert dq["row_conservation_passed"] is True
    assert len(dupes) == 84
    assert fact.duplicated(subset=["transaction_id"]).sum() == 0


def test_real_dataset_nulls_and_remediations(pipeline_outputs: tuple[dict, dict, Path]) -> None:
    dq, _, root = pipeline_outputs
    fact = pd.read_csv(root / "data" / "cleaned" / "fact_sales.csv")
    dim_cust = pd.read_csv(root / "data" / "cleaned" / "dim_customer.csv")
    dim_geo = pd.read_csv(root / "data" / "cleaned" / "dim_geography.csv")

    assert not fact.isna().any().any()
    assert not dim_cust.isna().any().any()
    assert set(dim_geo["region"]) == {"East", "West", "South", "North"}
    assert set(dim_cust["gender"]) == {"Male", "Female"}
    assert (dim_cust["age"] >= 15).all() and (dim_cust["age"] <= 100).all()
    assert (fact["discount_rate"] >= 0).all() and (fact["discount_rate"] <= 1).all()
    assert dq["recovered_order_dates"] == 483
    assert dq["recovered_delivery_dates"] == 469
    assert dq["remediated_discounts"] == 77


def test_key_case_negative_amounts_and_format_errors_unit(tmp_path: Path) -> None:
    assert parse_currency_number("₹1,250.50") == (1250.50, True)
    assert parse_currency_number("USD 320.25") == (320.25, True)
    assert parse_currency_number("INVALID") == (None, False)

    dt1, r1 = parse_flexible_date("18-Jul-2023")
    dt2, r2 = parse_flexible_date("20/04/2024")
    dt3, r3 = parse_flexible_date("02-21-2024")
    assert dt1 == pd.Timestamp("2023-07-18") and r1 is True
    assert dt2 == pd.Timestamp("2024-04-20") and r2 is True
    assert dt3 == pd.Timestamp("2024-02-21") and r3 is True
    assert parse_flexible_date("2024-13-45") == (None, False)

    assert canonicalize_region("Sth") == ("South", True)
    assert canonicalize_region("Nort") == ("North", True)
    assert canonicalize_gender("M") == ("Male", True)

    # Synthetic mini-CSV verifying quarantine of null sales, negative sales, and bad dates
    mini_csv = tmp_path / "mini.csv"
    pd.DataFrame([
        {
            "Transaction_ID": "T1", "Customer_ID": "C1", "Order_Date": "2024-01-10", "Delivery_Date": "2024-01-12",
            "Age": "30", "Gender": "M", "Income": "50000", "Region": "Sth", "State": "Kerala", "City": "Kochi",
            "Customer_Segment": "Consumer", "Product_Category": "Grocery", "Product": "Honey Jar",
            "Quantity": "2", "Unit_Price": "100", "Discount": "0.1", "Sales": "180", "Cost": "120", "Profit": "60",
            "Payment_Method": "UPI", "Delivery_Mode": "Standard", "Customer_Rating": "4", "Satisfaction_Level": "High", "Returned": "No",
        },
        {
            "Transaction_ID": "T2", "Customer_ID": "C1", "Order_Date": "2024-01-10", "Delivery_Date": "2024-01-12",
            "Age": "30", "Gender": "M", "Income": "50000", "Region": "South", "State": "Kerala", "City": "Kochi",
            "Customer_Segment": "Consumer", "Product_Category": "Grocery", "Product": "Honey Jar",
            "Quantity": "2", "Unit_Price": "100", "Discount": "0.1", "Sales": "-180", "Cost": "120", "Profit": "-300",
            "Payment_Method": "UPI", "Delivery_Mode": "Standard", "Customer_Rating": "4", "Satisfaction_Level": "High", "Returned": "No",
        },
        {
            "Transaction_ID": "T3", "Customer_ID": "C1", "Order_Date": "2024-13-45", "Delivery_Date": "",
            "Age": "30", "Gender": "M", "Income": "50000", "Region": "South", "State": "Kerala", "City": "Kochi",
            "Customer_Segment": "Consumer", "Product_Category": "Grocery", "Product": "Honey Jar",
            "Quantity": "2", "Unit_Price": "100", "Discount": "0.1", "Sales": "180", "Cost": "120", "Profit": "60",
            "Payment_Method": "UPI", "Delivery_Mode": "Standard", "Customer_Rating": "4", "Satisfaction_Level": "High", "Returned": "No",
        },
        {
            "Transaction_ID": "T4", "Customer_ID": "C1", "Order_Date": "2024-01-10", "Delivery_Date": "",
            "Age": "30", "Gender": "M", "Income": "50000", "Region": "South", "State": "Kerala", "City": "Kochi",
            "Customer_Segment": "Consumer", "Product_Category": "Grocery", "Product": "Honey Jar",
            "Quantity": "2", "Unit_Price": "100", "Discount": "0.1", "Sales": "", "Cost": "120", "Profit": "60",
            "Payment_Method": "UPI", "Delivery_Mode": "Standard", "Customer_Rating": "4", "Satisfaction_Level": "High", "Returned": "No",
        },
    ]).to_csv(mini_csv, index=False)

    m = run_cleaning_pipeline(mini_csv, tmp_path / "c", tmp_path / "q", tmp_path / "r")
    assert m["cleaned_rows"] == 1
    assert m["error_quarantined_rows"] == 3
    assert m["quarantine_reason_counts"] == {
        "ERR_NEGATIVE_AMOUNT": 1,
        "ERR_INVALID_DATE": 1,
        "ERR_INVALID_OR_NULL_SALES": 1,
    }


def test_region_slicer_and_cross_layer_reconciliation(pipeline_outputs: tuple[dict, dict, Path]) -> None:
    dq, recon, _ = pipeline_outputs
    pbi = recon["powerbi_semantic_metrics"]
    slices = pbi["region_slices"]

    assert set(slices.keys()) == {"East", "North", "South", "West"}
    assert abs(pbi["region_slicer_sum_sales"] - recon["csv_metrics"]["total_sales"]) < 0.01
    assert pbi["region_slicer_sum_rows"] == recon["csv_metrics"]["row_count"]
    assert recon["all_checks_passed"] is True
    assert recon["variances"]["sql_vs_csv_pct"] <= 0.1
    assert recon["variances"]["pbi_vs_csv_pct"] <= 0.1
    assert len(recon["csv_metrics"]["top10_products"]) == 10
    assert recon["checks"]["top10_products_exact_match"] is True
    assert recon["checks"]["monthly_trend_exact_match"] is True


def test_acceptance_criteria_kpis_and_slicers_present() -> None:
    dax_text = (ROOT / "powerbi" / "dax_measures.dax").read_text(encoding="utf-8")
    for kpi in ["Total Sales =", "Total Profit =", "Profit Margin % =", "Total Orders =", "Average Order Value =", "Total Units Sold ="]:
        assert kpi in dax_text

    preview_html = (ROOT / "powerbi" / "dashboard_preview.html").read_text(encoding="utf-8")
    for slicer_id in ['id="sRegion"', 'id="sCategory"', 'id="sChannel"', 'id="sYear"']:
        assert slicer_id in preview_html
