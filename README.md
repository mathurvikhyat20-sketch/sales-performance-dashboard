# Sales Performance Dashboard (Retail & E-Commerce)

An industry-grade end-to-end **Indian Retail & E-Commerce Analytics** solution built on `retail_customer_sales_dataset.csv` (`7,084` raw rows), combining **Python (`pandas`)**, **Oracle SQL (Star Schema, `GROUP BY`, `ROLLUP`, Window Functions)**, and **Power BI (`.pbip` Semantic Model, DAX, Theme, Interactive Preview)** with automated cross-layer reconciliation (`±0.1%` tolerance, achieving `0.0000%` variance).

---

## Project Architecture & Workflow

1. **Ingestion & `pandas` Cleaning (`src/clean_sales_data.py`):**
   - Ingests raw retail customer & sales transactions (`data/raw/retail_customer_sales_dataset.csv`, `7,084` rows, `24` columns).
   - Quarantines `84` duplicate `Transaction_ID` rows (`61` byte-identical + `23` format-variant duplicates) into `data/quarantine/quarantined_duplicates.csv`.
   - Recovers `483` non-ISO `Order_Date` and `469` non-ISO `Delivery_Date` strings (`DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`), imputes `120` missing/out-of-order `Delivery_Date`s via `Delivery_Mode` SLA lead days, fixes `159` `Region` typos/casing drift (`Sth`, `Nort`, `east`, `WEST`), standardizes `267` `Gender` variants (`M`, `F`, `male`, `FEMALE`), back-calculates `77` blank/out-of-range `Discount` anomalies, and imputes `146` `Age` (including `-12`, `999` outliers), `245` `Income`, and `585` rating/satisfaction gaps.
   - Emits normalized **Star Schema** CSVs (`fact_sales`, `dim_date`, `dim_product`, `dim_geography`, `dim_channel`, `dim_customer`) into `data/cleaned/`.
2. **Oracle SQL Warehouse (`sql/`):**
   - `sql/ddl/01_create_star_schema.sql`: Oracle 19c/21c/23ai DDL with PKs, FKs, `CHECK` constraints, FK indexes, and `ETL_RECONCILIATION_LOG`.
   - `sql/load/`: SQL*Loader `.ctl` control files and `oracle_bulk_loader.py` (`python-oracledb`).
   - `sql/views/03_analytical_views.sql`: `VW_SALES_DETAIL`, `VW_EXECUTIVE_KPI_SUMMARY`, `VW_MONTHLY_TREND`, `VW_TOP10_PRODUCTS`, `VW_REGIONAL_PERFORMANCE`.
   - `sql/queries/04_business_and_reconciliation_queries.sql`: `RANK()`, `DENSE_RANK()`, `LAG()`, rolling 3-month `AVG() OVER`, `GROUP BY ROLLUP`, and Region Slicer checks.
3. **Power BI Dashboard (`powerbi/`):**
   - Official Power BI Project (`powerbi/SalesPerformanceDashboard.pbip`) with TMDL semantic model (`6` tables, `11` DAX measures, Calendar/Product/Geography drill-down hierarchies), corporate theme (`RetailCorporateTheme.json`), build guide (`powerbi_build_guide.md`), and interactive HTML preview (`powerbi/dashboard_preview.html`).
4. **Cross-Layer Reconciliation & Testing (`src/reconcile.py`, `tests/test_pipeline.py`):**
   - Verifies row conservation, Total Sales variance (`0.0000% ≤ 0.1%`), Top 10 products, monthly trend, and Region Slicer reconciliation.

---

## Headline KPIs & Acceptance Criteria Verification

| Metric / Criterion | Target | Observed Result | Status |
| :--- | :--- | :--- | :---: |
| **Total Sales** | Match source within `±0.1%` | `INR 76,731,189.27` (`0.0000%` variance across CSV, SQL & Power BI model) | PASS |
| **Total Profit / Margin %** | Executive KPI coverage (`≥ 5` KPIs) | `INR 25,127,882.66` (`32.75%` margin; `11` DAX measures / `6` KPI cards) | PASS |
| **Transactions / AOV / Units** | Full order & volume visibility | `7,000` transactions · `INR 10,961.60` AOV · `21,068` units · `12.57%` return rate | PASS |
| **Slicers & Drill-Down** | `≥ 3` slicers + hierarchy drill-down | `4` slicers (`Region`, `Category`, `Delivery Mode`, `Year`) + 3 hierarchies | PASS |
| **Key Test Cases** | Nulls, duplicates, negatives, formats, region slicer | `5 / 5` automated `pytest` tests passing | PASS |

---

## Quickstart (Reproduce Everything Locally)

```powershell
# 1. Run pandas cleaning, quarantine & Star Schema builder
uv run python src/clean_sales_data.py

# 2. Run cross-layer reconciliation & generate reports
uv run python src/reconcile.py

# 3. Build interactive HTML dashboard preview
uv run python src/build_dashboard_preview.py

# 4. Regenerate submission PDFs
uv run python src/generate_submission_pdfs.py

# 5. Run automated verification suite
uv run pytest -v
```
