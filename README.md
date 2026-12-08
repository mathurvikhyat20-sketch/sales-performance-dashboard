# Sales Performance Dashboard (Retail & E-Commerce)

An industry-grade end-to-end **Retail & E-Commerce Analytics** solution combining **Python (`pandas`)**, **Oracle SQL (Star Schema, `GROUP BY`, `ROLLUP`, Window Functions)**, and **Power BI (`.pbip` Semantic Model, DAX, Theme, Interactive Preview)** with automated cross-layer reconciliation (`±0.1%` tolerance, achieving `0.0000%` variance).

---

## Project Architecture & Workflow

1. **Ingestion & `pandas` Cleaning (`src/clean_sales_data.py`):**
   - Ingests raw Kaggle-style retail & e-commerce transactions (`data/raw/retail_sales_raw.csv`, `5,062` rows).
   - Quarantines exact duplicates (`18` rows) and unrecoverable errors (`44` rows: null/invalid sales, negative amounts/quantities, invalid dates, missing geography).
   - Recovers formatted currency strings (`$1,250.50`, `USD 320.25`), non-ISO dates (`DD-MM-YYYY`, `MM/DD/YYYY`, `YYYY.MM.DD`), casing/whitespace drift, `State → Region` lookups, and sentinel `CUST-UNKNOWN` mappings.
   - Emits normalized **Star Schema** CSVs (`fact_sales`, `dim_date`, `dim_product`, `dim_geography`, `dim_channel`, `dim_customer`) into `data/cleaned/`.
2. **Oracle SQL Warehouse (`sql/`):**
   - `sql/ddl/01_create_star_schema.sql`: Oracle 19c/21c/23ai DDL with PKs, FKs, `CHECK` constraints, FK indexes, and `ETL_RECONCILIATION_LOG`.
   - `sql/load/`: SQL*Loader `.ctl` control files and `oracle_bulk_loader.py` (`python-oracledb`).
   - `sql/views/03_analytical_views.sql`: `VW_SALES_DETAIL`, `VW_EXECUTIVE_KPI_SUMMARY`, `VW_MONTHLY_TREND`, `VW_TOP10_PRODUCTS`, `VW_REGIONAL_PERFORMANCE`.
   - `sql/queries/04_business_and_reconciliation_queries.sql`: `RANK()`, `DENSE_RANK()`, `LAG()`, rolling 3-month `AVG() OVER`, `GROUP BY ROLLUP`, and Region Slicer checks.
3. **Power BI Dashboard (`powerbi/`):**
   - Official Power BI Project (`powerbi/SalesPerformanceDashboard.pbip`) with TMDL semantic model (`6` tables, `10` DAX measures, Calendar/Product/Geography drill-down hierarchies), corporate theme (`RetailCorporateTheme.json`), build guide (`powerbi_build_guide.md`), and interactive HTML preview (`powerbi/dashboard_preview.html`).
4. **Cross-Layer Reconciliation & Testing (`src/reconcile.py`, `tests/test_pipeline.py`):**
   - Verifies row conservation, Total Sales variance (`0.0000% ≤ 0.1%`), Top 10 products, monthly trend, and Region Slicer reconciliation.

---

## Headline KPIs & Acceptance Criteria Verification

| Metric / Criterion | Target | Observed Result | Status |
| :--- | :--- | :--- | :---: |
| **Total Sales** | Match source within `±0.1%` | `$4,069,385.90` (`0.0000%` variance across CSV, SQL & Power BI model) | PASS |
| **Total Profit / Margin %** | Executive KPI coverage (`≥ 5` KPIs) | `$883,971.04` (`21.72%` margin; `10` DAX measures / `6` KPI cards) | PASS |
| **Total Orders / AOV / Units** | Full order & volume visibility | `5,000` orders · `$813.88` AOV · `10,839` units | PASS |
| **Slicers & Drill-Down** | `≥ 3` slicers + hierarchy drill-down | `4` slicers (`Region`, `Category`, `Sales Channel`, `Year`) + 3 hierarchies | PASS |
| **Key Test Cases** | Nulls, duplicates, negatives, formats, region slicer | `7 / 7` automated `pytest` tests passing | PASS |

---

## Quickstart (Reproduce Everything Locally)

```powershell
# 1. Generate raw Kaggle-style dataset with injected DQ test cases
uv run python src/generate_kaggle_sample_csv.py

# 2. Run pandas cleaning, quarantine & Star Schema builder
uv run python src/clean_sales_data.py

# 3. Run cross-layer reconciliation & generate reports
uv run python src/reconcile.py

# 4. Build interactive HTML dashboard preview
uv run python src/build_dashboard_preview.py

# 5. Run automated verification suite
uv run pytest -v
```

> **Using your own Kaggle CSV:** Pass `--input path\to\your_kaggle_sales.csv` to `src/clean_sales_data.py`.
> **Exporting `.pbix`:** Open `powerbi/SalesPerformanceDashboard.pbip` in Microsoft Power BI Desktop, click **Refresh**, and use **File → Save As → `.pbix`** (see [powerbi/powerbi_build_guide.md](powerbi/powerbi_build_guide.md)).

---

## Deliverables Directory

- **Problem Statement & KPIs:** [docs/problem_statement_and_kpis.md](docs/problem_statement_and_kpis.md)
- **Star Schema & ER Diagram:** [docs/star_schema_diagram.md](docs/star_schema_diagram.md)
- **Python Cleaning & EDA:** [src/clean_sales_data.py](src/clean_sales_data.py), [src/reconcile.py](src/reconcile.py), [notebooks/01_sales_cleaning_and_eda.ipynb](notebooks/01_sales_cleaning_and_eda.ipynb)
- **Oracle SQL Scripts:** [sql/ddl/01_create_star_schema.sql](sql/ddl/01_create_star_schema.sql), [sql/load/oracle_bulk_loader.py](sql/load/oracle_bulk_loader.py), [sql/views/03_analytical_views.sql](sql/views/03_analytical_views.sql), [sql/queries/04_business_and_reconciliation_queries.sql](sql/queries/04_business_and_reconciliation_queries.sql)
- **Power BI Project & Preview:** [powerbi/SalesPerformanceDashboard.pbip](powerbi/SalesPerformanceDashboard.pbip), [powerbi/dax_measures.dax](powerbi/dax_measures.dax), [powerbi/powerbi_build_guide.md](powerbi/powerbi_build_guide.md), [powerbi/dashboard_preview.html](powerbi/dashboard_preview.html)
- **Reports:** [reports/data_quality_report.md](reports/data_quality_report.md), [reports/reconciliation_report.md](reports/reconciliation_report.md), [reports/insights_summary.md](reports/insights_summary.md)
- **Demo Video Prompt:** [docs/demo_video_prompt.md](docs/demo_video_prompt.md)
- **Automated Tests:** [tests/test_pipeline.py](tests/test_pipeline.py)

---

## Pushing to GitHub

```powershell
git remote add origin https://github.com/<your-username>/sales-performance-dashboard.git
git push -u origin main
```
