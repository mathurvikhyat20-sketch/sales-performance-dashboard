# Data Quality Report — Retail & E-Commerce Sales Pipeline

## 1. Summary Audit Trail

| Stage / Metric | Row Count | Share of Raw | Notes |
| :--- | ---: | ---: | :--- |
| **Raw Input Rows (`retail_sales_raw.csv`)** | 5,062 | 100.00% | Initial ingested CSV records |
| **Quarantined: Exact Duplicates** | 18 | 0.36% | Deduplicated on `(Order_ID, Product_ID, Order_Date, Sales, Quantity)` |
| **Quarantined: Unrecoverable Errors** | 44 | 0.87% | Null/invalid sales, negative amounts, invalid dates, missing geography |
| **Cleaned Valid Rows (`fact_sales.csv`)** | 5,000 | 98.78% | Reconciled rows loaded to Star Schema |
| **Row Conservation Check** | 5,062 | 100.00% | `Cleaned + Duplicates + Errors == Raw` (`True`) |

## 2. Quarantine Reason Breakdown

| Quarantine Rule Code | Rejected Rows | Action Taken |
| :--- | ---: | :--- |
| `DUPLICATE_ROW` | 18 | Routed to `data/quarantine/quarantined_duplicates.csv` |
| `ERR_INVALID_DATE` | 8 | Routed to `data/quarantine/quarantined_errors.csv` |
| `ERR_INVALID_OR_NULL_SALES` | 20 | Routed to `data/quarantine/quarantined_errors.csv` |
| `ERR_MISSING_GEOGRAPHY` | 4 | Routed to `data/quarantine/quarantined_errors.csv` |
| `ERR_NEGATIVE_AMOUNT` | 12 | Routed to `data/quarantine/quarantined_errors.csv` |

## 3. Automated Recoveries & Standardizations (Preserved Data)

| Remediation Rule | Records Repaired | Outcome |
| :--- | ---: | :--- |
| Currency / formatted `Sales` strings (`$1,250.50`, `USD ...`, whitespace) | 15 | Stripped symbols & converted to `NUMBER(12,2)` |
| Non-ISO `Order_Date` formats (`DD-MM-YYYY`, `MM/DD/YYYY`, `YYYY.MM.DD`) | 12 | Normalized to ISO `YYYY-MM-DD` |
| Whitespace / casing drift (`Region`, `Sales_Channel`) | 28 | Normalized to canonical Title Case |
| Null `Region` imputed from `State` lookup | 8 | Mapped deterministically via `STATE_TO_REGION` |
| Null `Customer_ID` mapped to sentinel | 10 | Assigned `CUST-UNKNOWN` in `DIM_CUSTOMER` |

## 4. Financial & Star Schema Totals

- **Cleaned Total Sales:** `$4,069,385.90`
- **Cleaned Total Profit:** `$883,971.04`
- **Overall Profit Margin:** `21.72%`
- **Distinct Valid Orders:** `5,000`
- **Total Units Sold:** `10,839`

### Star Schema Table Row Counts

| Table | Row Count |
| :--- | ---: |
| `dim_date_rows` | 734 |
| `dim_customer_rows` | 451 |
| `dim_product_rows` | 40 |
| `dim_geography_rows` | 16 |
| `dim_channel_rows` | 3 |
| `fact_sales_rows` | 5,000 |
