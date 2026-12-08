"""
Automated verification tests for Sales Performance Dashboard ETL,
key test cases (nulls, duplicates, negative amounts, data format errors, region slicer),
and measurable acceptance criteria (<= 0.1% variance, Top 10 products, monthly trend).
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from src.clean_sales_data import (
    parse_currency_number,
    parse_flexible_date,
    run_cleaning_pipeline,
)
from src.reconcile import run_reconciliation

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def pipeline_outputs(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict, dict, Path]:
    """Run cleaning and reconciliation on the project raw dataset."""
    cleaned_dir = ROOT / "data" / "cleaned"
    quarantine_dir = ROOT / "data" / "quarantine"
    reports_dir = ROOT / "reports"

    dq = run_cleaning_pipeline(
        ROOT / "data" / "raw" / "retail_sales_raw.csv",
        cleaned_dir,
        quarantine_dir,
        reports_dir,
    )
    recon = run_reconciliation(cleaned_dir, reports_dir)
    return dq, recon, ROOT


def test_key_case_null_handling(pipeline_outputs: tuple[dict, dict, Path]) -> None:
    dq, _, root = pipeline_outputs
    cleaned_fact = pd.read_csv(root / "data" / "cleaned" / "fact_sales.csv")
    dim_cust = pd.read_csv(root / "data" / "cleaned" / "dim_customer.csv")
    errors = pd.read_csv(root / "data" / "quarantine" / "quarantined_errors.csv")

    assert not cleaned_fact.isna().any().any(), "No nulls allowed in FACT_SALES"
    assert "CUST-UNKNOWN" in set(dim_cust["customer_id"]), "Null Customer_ID should map to CUST-UNKNOWN"
    assert dq["imputed_region_from_state"] == 8
    assert dq["imputed_unknown_customer"] == 10
    assert (errors["quarantine_reason"] == "ERR_MISSING_GEOGRAPHY").sum() == 4


def test_key_case_duplicate_removal(pipeline_outputs: tuple[dict, dict, Path]) -> None:
    dq, _, root = pipeline_outputs
    dupes = pd.read_csv(root / "data" / "quarantine" / "quarantined_duplicates.csv")
    fact = pd.read_csv(root / "data" / "cleaned" / "fact_sales.csv")

    assert dq["duplicate_rows"] == 18
    assert len(dupes) == 18
    assert fact.duplicated(subset=["order_id", "product_key"]).sum() == 0


def test_key_case_negative_amounts_quarantined(pipeline_outputs: tuple[dict, dict, Path]) -> None:
    _, _, root = pipeline_outputs
    fact = pd.read_csv(root / "data" / "cleaned" / "fact_sales.csv")
    errors = pd.read_csv(root / "data" / "quarantine" / "quarantined_errors.csv")

    assert (fact["sales_amount"] > 0).all()
    assert (fact["quantity"] > 0).all()
    assert (errors["quarantine_reason"] == "ERR_NEGATIVE_AMOUNT").sum() == 12


def test_key_case_data_format_errors(pipeline_outputs: tuple[dict, dict, Path]) -> None:
    dq, _, root = pipeline_outputs
    errors = pd.read_csv(root / "data" / "quarantine" / "quarantined_errors.csv")

    assert parse_currency_number("$1,250.50") == (1250.50, True)
    assert parse_currency_number("USD 320.25") == (320.25, True)
    assert parse_currency_number("INVALID") == (None, False)

    dt, recovered = parse_flexible_date("15-03-2024")
    assert dt == pd.Timestamp("2024-03-15") and recovered is True
    assert parse_flexible_date("2024-13-45") == (None, False)

    assert dq["recovered_currency_sales"] == 15
    assert dq["recovered_date_formats"] == 12
    assert (errors["quarantine_reason"] == "ERR_INVALID_DATE").sum() == 8
    assert (errors["quarantine_reason"] == "ERR_INVALID_OR_NULL_SALES").sum() == 20


def test_key_case_region_slicer_reconciliation(pipeline_outputs: tuple[dict, dict, Path]) -> None:
    _, recon, _ = pipeline_outputs
    pbi = recon["powerbi_semantic_metrics"]
    slices = pbi["region_slices"]

    assert set(slices.keys()) == {"East", "North", "South", "West"}
    assert abs(pbi["region_slicer_sum_sales"] - recon["csv_metrics"]["total_sales"]) < 0.01
    assert pbi["region_slicer_sum_rows"] == recon["csv_metrics"]["row_count"]
    for region_data in slices.values():
        assert len(region_data["top3_products"]) == 3


def test_acceptance_criteria_cross_layer_reconciliation(pipeline_outputs: tuple[dict, dict, Path]) -> None:
    dq, recon, _ = pipeline_outputs

    assert dq["row_conservation_passed"] is True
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
