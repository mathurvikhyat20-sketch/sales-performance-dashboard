# Cross-System Reconciliation Report (CSV vs. Oracle SQL vs. Power BI)

**Overall Verification Status:** `PASS` (Tolerance: `<= 0.1%`)

> Note: SQL layer verification below was executed against the exact Star-Schema CSVs using ANSI/Oracle-equivalent `JOIN`, `GROUP BY`, `RANK() OVER`, and `LAG() OVER` queries via SQLite in-memory verification because an Oracle Database instance is not installed in this local environment. When connected to Oracle Database, run `sql/queries/03_reconciliation_checks.sql` to verify directly against Oracle.

## 1. Row Count & Total Sales Reconciliation

| System Layer | Row Count | Total Sales | Variance vs. Cleaned CSV | Variance % | Status |
| :--- | ---: | ---: | ---: | ---: | :---: |
| **Raw Source CSV** (`retail_sales_raw.csv`) | 5,062 | N/A (contains 62 quarantined rows) | — | — | Audited |
| **Cleaned Star-Schema CSV** (`fact_sales.csv`) | 5,000 | $4,069,385.90 | $0.00 | 0.0000% | Baseline |
| **SQL Star-Schema Layer** (`FACT_SALES`) | 5,000 | $4,069,385.90 | $0.00 | 0.0000% | PASS |
| **Power BI Semantic Model** (`[Total Sales]`) | 5,000 | $4,069,385.90 | $0.00 | 0.0000% | PASS |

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

| Region Slicer Value | Rows | Total Sales | Total Profit | Distinct Orders |
| :--- | ---: | ---: | ---: | ---: |
| **East** | 1,544 | $1,279,008.40 | $276,348.49 | 1,544 |
| **North** | 856 | $643,273.00 | $140,378.95 | 856 |
| **South** | 1,191 | $1,002,236.41 | $216,842.90 | 1,191 |
| **West** | 1,409 | $1,144,868.09 | $250,400.70 | 1,409 |
| **Sum of All Regions** | 5,000 | $4,069,385.90 | $883,971.04 | — |

## 4. Top 10 Products Cross-Check (CSV vs. SQL `RANK()`)

| Rank | Product ID | Product Name | Category | Total Sales | Units |
| :---: | :--- | :--- | :--- | ---: | ---: |
| 1 | `PROD-010` | LG C4 42" OLED Display | Electronics | $476,542.55 | 423 |
| 2 | `PROD-005` | Apple MacBook Air M3 13" | Electronics | $467,954.20 | 459 |
| 3 | `PROD-011` | Herman Miller Aeron Chair | Furniture | $439,976.25 | 364 |
| 4 | `PROD-006` | Samsung Galaxy Tab S9 | Electronics | $301,183.05 | 400 |
| 5 | `PROD-003` | Dell UltraSharp 27 4K Monitor | Electronics | $242,022.00 | 444 |
| 6 | `PROD-016` | Steelcase Leap Ergonomic Chair | Furniture | $239,994.00 | 262 |
| 7 | `PROD-017` | Uplift V2 Bamboo Desk | Furniture | $212,356.20 | 324 |
| 8 | `PROD-012` | Secretlab TITAN Evo Chair | Furniture | $198,298.80 | 385 |
| 9 | `PROD-002` | Sony WH-1000XM5 Headphones | Electronics | $168,876.75 | 454 |
| 10 | `PROD-013` | FlexiSpot E7 Standing Desk | Furniture | $166,141.15 | 373 |
