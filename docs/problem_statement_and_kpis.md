# Problem Statement & KPI Definitions — Sales Performance Dashboard

## 1. Executive Problem Statement

**Domain:** Indian Retail & E-Commerce (`retail_customer_sales_dataset.csv`)

Regional retail and e-commerce leadership requires a single, reconciled source of truth across omnichannel orders (`Standard`, `Express`, `Same-Day` delivery across `UPI`, `Credit Card`, `Debit Card`, `Net Banking`, and `Cash on Delivery`). Raw exports (`7,084` records, `24` columns) contain operational data defects:

1. **Duplicate transactions** (`84` duplicate `Transaction_ID` records, including `23` format-shifted duplicates).
2. **Region & Gender drift** (typos like `Sth`, `Nort`, mixed casing `east`, `WEST`, `M`/`F`/`female`).
3. **Mixed date formats & missing deliveries** (`483` non-ISO `Order_Date`s, `469` non-ISO `Delivery_Date`s, `106` blanks, and `55` out-of-order deliveries).
4. **Discount & demographic anomalies** (`71` blank and `6` out-of-range discounts `< 0` or `> 1`; `142` blank + `6` outlier Ages `-12`, `999`; `253` blank Incomes; missing ratings/satisfaction).

### Project Objective
Build an end-to-end **Sales Performance Dashboard** pipeline in **Python (`pandas`)**, **Oracle SQL**, and **Power BI** that cleans and quarantines defects, loads a 6-table Star Schema, reconciles row counts and `Total Sales` within `±0.1%` (achieving `0.0000%`), and delivers `≥ 5` KPIs and `≥ 3` interactive slicers with drill-down.

---

## 2. Formal KPI Definitions

| # | KPI Name | Formula | Oracle SQL / DAX |
| :-: | :--- | :--- | :--- |
| **1** | **Total Sales (Revenue)** | $\sum \text{Sales}$ | **SQL:** `SUM(sales_amount)` · **DAX:** `SUM(fact_sales[sales_amount])` |
| **2** | **Total Profit** | $\sum \text{Profit}$ | **SQL:** `SUM(profit_amount)` · **DAX:** `SUM(fact_sales[profit_amount])` |
| **3** | **Profit Margin %** | $\frac{\sum \text{Profit}}{\sum \text{Sales}} \times 100$ | **DAX:** `DIVIDE([Total Profit], [Total Sales], 0)` |
| **4** | **Total Transactions** | $|\{\text{Transaction\_ID}\}|$ | **DAX:** `DISTINCTCOUNT(fact_sales[transaction_id])` |
| **5** | **Average Order Value (AOV)** | $\frac{\sum \text{Sales}}{|\{\text{Transaction\_ID}\}|}$ | **DAX:** `DIVIDE([Total Sales], [Total Orders], 0)` |
| **6** | **Total Units Sold** | $\sum \text{Quantity}$ | **DAX:** `SUM(fact_sales[quantity])` |
| **7** | **MoM Sales Growth %** | $\frac{\text{Sales}_t - \text{Sales}_{t-1}}{\text{Sales}_{t-1}} \times 100$ | **SQL:** `LAG()` window · **DAX:** `PREVIOUSMONTH()` |
| **8** | **Return Rate %** | $\frac{\text{Returned = Y}}{\text{Total Transactions}} \times 100$ | **DAX:** `DIVIDE(CALCULATE(COUNTROWS(fact_sales), is_returned="Y"), COUNTROWS(fact_sales), 0)` |
