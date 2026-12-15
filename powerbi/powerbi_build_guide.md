# Power BI Dashboard Build & `.pbix` Export Guide

## 1. Included Power BI Assets

Because `.pbix` is a proprietary binary archive produced by **Microsoft Power BI Desktop**, this repository provides the official **Power BI Project (`.pbip`)** source-controlled format alongside DAX, Power Query M, theme JSON, and an interactive HTML preview:

- `powerbi/SalesPerformanceDashboard.pbip` — Power BI Project entry point (opens directly in Power BI Desktop 2024+).
- `powerbi/SalesPerformanceDashboard.SemanticModel/` — Complete **TMDL** Star Schema (`fact_sales` + 5 conformed dimensions, active/inactive relationships, hierarchies, Power Query M partitions, and 11 DAX measures).
- `powerbi/dax_measures.dax` — Standalone DAX measure library.
- `powerbi/RetailCorporateTheme.json` — Corporate visual theme JSON.
- `powerbi/dashboard_preview.html` — Self-contained interactive HTML dashboard rendered from the exact reconciled dataset (`retail_customer_sales_dataset.csv`).

---

## 2. Generating the `.pbix` File in Power BI Desktop

1. Open **Microsoft Power BI Desktop** and open `powerbi/SalesPerformanceDashboard.pbip`.
2. Click **Home → Refresh** to load the reconciled CSVs from `data/cleaned/` (or switch the Power Query M source to `Oracle.Database("host:1521/service")`).
3. Apply theme: **View → Themes → Browse for themes** → select `powerbi/RetailCorporateTheme.json`.
4. Configure the two-page report canvas (16:9, `1280 × 720`):

### Page 1: Executive Sales Overview
- **Top Slicer Bar (4 Slicers — satisfies ≥ 3 slicers criterion):**
  1. `dim_geography[region]` (`East`, `West`, `South`, `North`)
  2. `dim_product[category]` (`Electronics`, `Furniture`, `Clothing`, `Office Supplies`, `Grocery`)
  3. `dim_channel[delivery_mode]` (`Standard`, `Express`, `Same-Day`) — plus optional `payment_method` / `customer_segment`
  4. `dim_date[year_month]`
- **KPI Card Row (6 Cards — satisfies ≥ 5 KPIs criterion):**
  1. `Total Sales`
  2. `Total Profit`
  3. `Profit Margin %`
  4. `Total Orders`
  5. `Average Order Value`
  6. `Total Units Sold`
- **Core Visuals:**
  - **Monthly Sales Trend (Line & Clustered Column Chart):** Axis = `dim_date[Calendar Hierarchy]` (`Year → Quarter → Month → Date`), Values = `[Total Sales]`, Secondary = `[MoM Sales Growth %]`.
  - **Regional Performance (Clustered Bar Chart):** Axis = `dim_geography[Geography Hierarchy]` (`Region → State → City` drill-down), Values = `[Total Sales]` & `[Total Profit]`.
  - **Top 10 Products (Horizontal Bar Chart):** Axis = `dim_product[product_name]`, Values = `[Total Sales]`, Visual-level Top N Filter = `Top 10` by `[Total Sales]`.
  - **Delivery & Payment Mix (Donut Chart):** Legend = `dim_channel[delivery_mode]`, Values = `[Total Sales]`.

5. Click **File → Save As → `SalesPerformanceDashboard.pbix`** inside `powerbi/`.
