# Power BI Dashboard Build & `.pbix` Export Guide

## 1. Included Power BI Assets

Because `.pbix` is a proprietary binary archive produced by **Microsoft Power BI Desktop**, this repository provides the official **Power BI Project (`.pbip`)** source-controlled format alongside DAX, Power Query M, theme JSON, and an interactive HTML preview:

- `powerbi/SalesPerformanceDashboard.pbip` — Power BI Project entry point (opens directly in Power BI Desktop 2024+).
- `powerbi/SalesPerformanceDashboard.SemanticModel/` — Complete **TMDL** Star Schema (`fact_sales` + 5 conformed dimensions, active/inactive relationships, hierarchies, Power Query M partitions, and 10 DAX measures).
- `powerbi/dax_measures.dax` — Standalone DAX measure library.
- `powerbi/RetailCorporateTheme.json` — Corporate visual theme JSON.
- `powerbi/dashboard_preview.html` — Self-contained interactive HTML dashboard rendered from the exact reconciled dataset for browser review.

---

## 2. Generating the `.pbix` File in Power BI Desktop

1. Open **Microsoft Power BI Desktop** (enable *Power BI Project (.pbip) save option* under `File > Options and settings > Options > Preview features` if using an older 2023/2024 build).
2. Open `powerbi/SalesPerformanceDashboard.pbip`.
3. Click **Home → Refresh** to load the reconciled CSVs from `data/cleaned/` (or switch the Power Query M source to `Oracle.Database("host:1521/service")` pointing to `FACT_SALES` and `DIM_*`).
4. Apply theme: **View → Themes → Browse for themes** → select `powerbi/RetailCorporateTheme.json`.
5. Configure the two-page report canvas (16:9, `1280 × 720`):

### Page 1: Executive Sales Overview
- **Top Slicer Bar (4 Slicers — satisfies ≥ 3 slicers criterion):**
  1. `dim_geography[region]` (Tile / Dropdown slicer: `North`, `South`, `East`, `West`)
  2. `dim_product[category]` (Dropdown slicer: `Electronics`, `Furniture`, `Office Supplies`, `Apparel`)
  3. `dim_channel[channel_name]` (Tile slicer: `E-Commerce`, `Retail Store`, `Mobile App`)
  4. `dim_date[year_month]` (Between / Dropdown date slicer)
- **KPI Card Row (6 Cards — satisfies ≥ 5 KPIs criterion):**
  1. `Total Sales`
  2. `Total Profit`
  3. `Profit Margin %`
  4. `Total Orders`
  5. `Average Order Value`
  6. `Total Units Sold`
- **Core Visuals:**
  - **Monthly Sales Trend (Line & Clustered Column Chart):** Axis = `dim_date[Calendar Hierarchy]` (supports drill-down `Year → Quarter → Month → Date`), Values = `[Total Sales]`, Secondary = `[MoM Sales Growth %]`.
  - **Regional Performance (Clustered Bar Chart):** Axis = `dim_geography[Geography Hierarchy]` (`Region → State → City` drill-down), Values = `[Total Sales]` & `[Total Profit]`.
  - **Top 10 Products (Horizontal Bar Chart):** Axis = `dim_product[product_name]`, Values = `[Total Sales]`, Visual-level Top N Filter = `Top 10` by `[Total Sales]` (or `[Product Sales Rank] <= 10`).
  - **Channel Mix (Donut Chart):** Legend = `dim_channel[channel_name]`, Values = `[Total Sales]`.

### Page 2: Product & Regional Drill-Down
- **Decomposition / Matrix Visual:** Rows = `dim_geography[Geography Hierarchy]`, Columns = `dim_product[Product Hierarchy]`, Values = `[Total Sales]`, `[Total Profit]`, `[Profit Margin %]`, `[Total Units Sold]`.
- **Reconciliation Verification Card:** Displays `COUNTROWS(fact_sales)` and `[Total Sales]` to confirm exact match against `reports/reconciliation_report.md`.

6. Click **File → Save As → `SalesPerformanceDashboard.pbix`** inside `powerbi/`.
