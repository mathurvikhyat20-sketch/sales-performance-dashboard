# Cross-System Reconciliation Report (CSV vs. Oracle SQL vs. Power BI)

**Overall Verification Status:** `PASS` (Tolerance: `<= 0.1%`)

## 1. Row Count & Total Sales Reconciliation

| System Layer | Row Count | Total Sales | Variance vs. Cleaned CSV | Variance % | Status |
| :--- | ---: | ---: | ---: | ---: | :---: |
| **Raw Source CSV** (`retail_customer_sales_dataset.csv`) | 7,084 | N/A (84 duplicate rows quarantined) | — | — | Audited |
| **Cleaned Star-Schema CSV** (`fact_sales.csv`) | 7,000 | INR 76,731,189.27 | INR 0.00 | 0.0000% | Baseline |
| **SQL Star-Schema Layer** (`FACT_SALES`) | 7,000 | INR 76,731,189.27 | INR 0.00 | 0.0000% | PASS |
| **Power BI Semantic Model** (`[Total Sales]`) | 7,000 | INR 76,731,189.27 | INR 0.00 | 0.0000% | PASS |

## 2. Acceptance Criteria & Test Case Matrix

| Check | Result |
| :--- | :---: |
| `row_conservation_raw_to_cleaned` | PASS |
| `row_count_csv_vs_sql` | PASS |
| `row_count_csv_vs_powerbi` | PASS |
| `sales_within_0_1_pct_sql` | PASS |
| `sales_within_0_1_pct_powerbi` | PASS |
| `top10_products_exact_match` | PASS |
| `monthly_trend_exact_match` | PASS |
| `region_slicer_reconciled` | PASS |

## 3. Region Slicer Reconciliation

| Region Slicer Value | Rows | Total Sales | Total Profit | Distinct Transactions |
| :--- | ---: | ---: | ---: | ---: |
| **East** | 1,765 | INR 20,018,192.35 | INR 6,607,664.00 | 1,765 |
| **North** | 1,676 | INR 18,063,891.81 | INR 5,869,535.54 | 1,676 |
| **South** | 1,761 | INR 18,890,109.55 | INR 6,177,763.05 | 1,761 |
| **West** | 1,798 | INR 19,758,995.56 | INR 6,472,920.07 | 1,798 |
| **Sum of All Regions** | 7,000 | INR 76,731,189.27 | INR 25,127,882.66 | — |

## 4. Top 10 Products Cross-Check (CSV vs. SQL `RANK()`)

| Rank | Product ID | Product Name | Category | Total Sales | Units |
| :---: | :--- | :--- | :--- | ---: | ---: |
| 1 | `PROD-007` | LED Monitor | Electronics | INR 7,859,851.28 | 1,204 |
| 2 | `PROD-010` | Wireless Mouse | Electronics | INR 7,742,278.92 | 1,223 |
| 3 | `PROD-009` | USB-C Hub | Electronics | INR 7,523,589.74 | 1,220 |
| 4 | `PROD-008` | Laptop Stand | Electronics | INR 7,347,640.69 | 1,154 |
| 5 | `PROD-006` | Bluetooth Speaker | Electronics | INR 7,166,196.76 | 1,173 |
| 6 | `PROD-013` | Filing Cabinet | Furniture | INR 5,880,199.69 | 650 |
| 7 | `PROD-015` | Study Table | Furniture | INR 5,493,977.41 | 567 |
| 8 | `PROD-011` | Bean Bag | Furniture | INR 5,479,646.08 | 612 |
| 9 | `PROD-014` | Office Chair | Furniture | INR 4,941,685.01 | 613 |
| 10 | `PROD-012` | Bookshelf | Furniture | INR 4,262,385.69 | 519 |
