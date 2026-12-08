# Problem Statement & KPI Definitions — Sales Performance Dashboard

## 1. Executive Problem Statement

**Domain:** Retail & E-Commerce (Multi-Channel: E-Commerce Web, Mobile App, and Physical Retail Stores)

Regional retail and e-commerce leadership currently lacks a single, reconciled source of truth for commercial performance. Raw transaction exports from order-management systems (modeled on Kaggle Retail / Superstore multi-channel CSV extracts) suffer from common operational data defects:

1. **Duplicate order-line extracts** from retry/batch export jobs inflating gross revenue.
2. **Negative sales and quantity anomalies** (unlinked returns/chargebacks or POS entry errors) distorting gross sales totals.
3. **Missing (null) dimensions and metrics** (missing `Customer_ID`, missing `Region`, or blank `Sales` amounts).
4. **Inconsistent formatting** (currency symbols like `$1,250.50` / `USD 450.00`, mixed date formats such as `DD-MM-YYYY`, `MM/DD/YYYY`, and `YYYY.MM.DD`, plus inconsistent casing/whitespace in `Region` and `Sales_Channel`).

Without an automated cleaning, quarantine, and cross-system reconciliation layer, spreadsheet-based reports diverge from database totals and BI dashboards—eroding executive trust.

### Project Objective
Design and deliver an end-to-end **Sales Performance Dashboard** pipeline that:
- Ingests raw retail & e-commerce CSV data via **Python (`pandas`)**, applies deterministic cleaning, standardization, and quarantine rules, and emits an auditable **Data Quality Report**.
- Loads normalized dimensional tables and a central sales fact table into **Oracle Database (Oracle SQL)** using Star Schema modeling, analytical views, `GROUP BY` aggregations, and SQL window functions (`RANK`, `DENSE_RANK`, `SUM() OVER`, `LAG`, `ROLLUP`).
- Connects **Power BI** to the reconciled Oracle/cleaned star schema with **at least 5 executive KPI cards**, **3+ interactive slicers** (`Region`, `Category`, `Sales_Channel`, `Year-Month`), **Top 10 Products** ranking, **Monthly Revenue Trend**, **Regional Performance breakdown**, and **drill-down** from Region → State → City and Category → Sub-Category → Product.
- Reconciles **row counts** and **Total Sales** across Raw/Cleaned CSV, Oracle SQL, and Power BI within a strict **±0.1% tolerance** (target: 0.00% variance).

---

## 2. Measurable Acceptance Criteria

| ID | Criterion | Target / Threshold | Verification Method |
| :--- | :--- | :--- | :--- |
| **AC-1** | **Total Sales Reconciliation** | Variance ≤ **0.1%** across Cleaned CSV, Oracle SQL, and Power BI | Automated reconciliation script + SQL audit view |
| **AC-2** | **Row Count Reconciliation** | Exact match (`0` unexplained rows): `Raw Rows = Cleaned Rows + Quarantined Rows` | Data-quality audit log & unit tests |
| **AC-3** | **Top 10 Products Accuracy** | Identical product ranking and sales values across Python, Oracle SQL (`RANK()`), and Power BI | Cross-check assertion in `tests/test_pipeline.py` |
| **AC-4** | **Monthly Trend Accuracy** | Identical YYYY-MM revenue & MoM % across Python, Oracle SQL (`LAG()`), and Power BI | Cross-check assertion in `tests/test_pipeline.py` |
| **AC-5** | **Dashboard KPI Coverage** | **≥ 5 KPIs** rendered as executive KPI cards (7 defined below) | Power BI semantic model & report definition |
| **AC-6** | **Interactive Slicers & Drill-Down** | **≥ 3 slicers** (`Region`, `Category`, `Sales Channel`, `Date/Year-Month`) + hierarchy drill-down | Power BI report slicers & hierarchy definitions |
| **AC-7** | **Key Test Cases Handled** | Nulls, duplicate rows, negative amounts, data format errors, and Region slicer verified | Automated `pytest` suite (`tests/test_pipeline.py`) |

---

## 3. Formal KPI Definitions

All KPIs operate on **reconciled valid transactions** (`fact_sales`), after duplicate removal, format normalization, and quarantine of unrecoverable/negative-amount anomalies.

| # | KPI Name | Business Definition | Formula (Mathematical) | Oracle SQL / DAX Expression | Granularity / Slicer Sensitivity |
| :-: | :--- | :--- | :--- | :--- | :--- |
| **1** | **Total Sales (Revenue)** | Total gross-of-return net-of-discount sales revenue across valid order lines | $\sum \text{Sales}$ | **SQL:** `SUM(f.sales_amount)`<br>**DAX:** `SUM(fact_sales[sales_amount])` | Dynamic across Region, Category, Channel, Date |
| **2** | **Total Profit** | Total net profit earned across valid order lines | $\sum \text{Profit}$ | **SQL:** `SUM(f.profit_amount)`<br>**DAX:** `SUM(fact_sales[profit_amount])` | Dynamic across all slicers |
| **3** | **Profit Margin %** | Profitability ratio showing profit generated per dollar of sales | $\frac{\sum \text{Profit}}{\sum \text{Sales}} \times 100$ | **SQL:** `ROUND(SUM(profit_amount) / NULLIF(SUM(sales_amount), 0) * 100, 2)`<br>**DAX:** `DIVIDE([Total Profit], [Total Sales], 0)` | Dynamic across all slicers |
| **4** | **Total Orders** | Count of unique valid customer orders | $|\{\text{Order\_ID}\}|$ | **SQL:** `COUNT(DISTINCT f.order_id)`<br>**DAX:** `DISTINCTCOUNT(fact_sales[order_id])` | Dynamic across all slicers |
| **5** | **Average Order Value (AOV)** | Average revenue generated per distinct order | $\frac{\sum \text{Sales}}{|\{\text{Order\_ID}\}|}$ | **SQL:** `SUM(sales_amount) / NULLIF(COUNT(DISTINCT order_id), 0)`<br>**DAX:** `DIVIDE([Total Sales], [Total Orders], 0)` | Dynamic across all slicers |
| **6** | **Total Units Sold** | Total physical/digital unit volume sold | $\sum \text{Quantity}$ | **SQL:** `SUM(f.quantity)`<br>**DAX:** `SUM(fact_sales[quantity])` | Dynamic across all slicers |
| **7** | **MoM Sales Growth %** | Month-over-Month percentage change in Total Sales | $\frac{\text{Sales}_t - \text{Sales}_{t-1}}{\text{Sales}_{t-1}} \times 100$ | **SQL:** `(rev - LAG(rev) OVER (ORDER BY year_month)) / NULLIF(LAG(rev) OVER (...), 0) * 100`<br>**DAX:** `DIVIDE([Total Sales] - [Prior Month Sales], [Prior Month Sales])` | Evaluates along `dim_date` calendar hierarchy |
| **8** | **Average Discount %** | Mean discount rate applied across order lines | $\frac{1}{N} \sum \text{Discount}$ | **SQL:** `ROUND(AVG(f.discount_rate) * 100, 2)`<br>**DAX:** `AVERAGE(fact_sales[discount_rate])` | Dynamic across all slicers |

---

## 4. Data Cleaning & Quarantine Policy

| Anomaly Type | Detection Rule | Resolution Policy | Destination |
| :--- | :--- | :--- | :--- |
| **Exact Duplicate Row** | Identical `(Order_ID, Product_ID, Order_Date, Sales)` | Keep first occurrence; remove subsequent duplicates | `data/quarantine/quarantined_duplicates.csv` |
| **Currency / Numeric Formatting** | Strings containing `$`, `,`, `USD`, or leading/trailing spaces | Strip currency symbols/commas/spaces; cast to `float(2)` | Recovered into `fact_sales` |
| **Unparseable `Sales` or Null `Sales`** | Blank/null `Sales` or non-numeric strings (`N/A`, `ERROR`, etc.) | Cannot fabricate monetary value; reject row | `data/quarantine/quarantined_errors.csv` (`ERR_INVALID_OR_NULL_SALES`) |
| **Negative `Sales` or `Quantity`** | `Sales <= 0` or `Quantity <= 0` | Exclude from positive gross sales fact; isolate for returns audit | `data/quarantine/quarantined_errors.csv` (`ERR_NEGATIVE_AMOUNT`) |
| **Alternate Date Format** | `DD-MM-YYYY`, `MM/DD/YYYY`, `YYYY.MM.DD` | Parse deterministically and normalize to ISO `YYYY-MM-DD` | Recovered into `fact_sales` |
| **Invalid / Null `Order_Date`** | Unparseable calendar date (e.g. `2024-13-45`) or blank | Reject row to protect time-series integrity | `data/quarantine/quarantined_errors.csv` (`ERR_INVALID_DATE`) |
| **Null `Region` with valid `State`** | `Region` is blank, `State` maps deterministically to a US Region | Impute `Region` from `STATE_TO_REGION` lookup | Recovered into `fact_sales` |
| **Null `Region` AND Null `State`** | Both `Region` and `State` blank | Reject row (cannot assign regional hierarchy) | `data/quarantine/quarantined_errors.csv` (`ERR_MISSING_GEOGRAPHY`) |
| **Null `Customer_ID`** | `Customer_ID` is blank | Map to sentinel customer `CUST-UNKNOWN` (`Unknown Customer`, `Consumer`) | Recovered into `dim_customer` & `fact_sales` |
| **Whitespace / Casing Drift** | `Region`, `Sales_Channel`, `Category` with extra spaces or mixed case | Trim whitespace and normalize to canonical Title Case | Recovered into `fact_sales` |
