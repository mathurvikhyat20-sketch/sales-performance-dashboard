# Data Quality Report — Retail Customer & Sales Dataset

## 1. Summary Audit Trail

| Stage / Metric | Row Count | Share of Raw | Notes |
| :--- | ---: | ---: | :--- |
| **Raw Input Rows (`retail_customer_sales_dataset.csv`)** | 7,084 | 100.00% | Initial ingested CSV records (24 columns) |
| **Quarantined: Duplicate `Transaction_ID` Rows** | 84 | 1.19% | Deduplicated after date/casing normalization (exact + format-variant dupes) |
| **Quarantined: Unrecoverable Errors** | 0 | 0.00% | Missing/negative core financial amounts or corrupt order dates |
| **Cleaned Valid Rows (`fact_sales.csv`)** | 7,000 | 98.81% | Reconciled rows loaded to Star Schema |
| **Row Conservation Check** | 7,084 | 100.00% | `Cleaned + Duplicates + Errors == Raw` (`True`) |

## 2. Automated Remediations & Standardizations

| Anomaly / Defect Type | Records Repaired | Resolution Policy |
| :--- | ---: | :--- |
| Non-ISO `Order_Date` formats (`DD-Mon-YYYY`, `DD/MM/YYYY`, `MM-DD-YYYY`) | 483 | Parsed deterministically and standardized to ISO `YYYY-MM-DD` |
| Non-ISO `Delivery_Date` formats | 469 | Standardized to ISO `YYYY-MM-DD` |
| Missing or out-of-order `Delivery_Date` (`< Order_Date`) | 120 | Imputed using `Delivery_Mode` SLA lead days (`Same-Day=0`, `Express=2`, `Standard=5`) |
| `Region` typos & casing drift (`Sth`, `Nort`, `east`, `WEST`, `north`) | 159 | Corrected typos and normalized to Title Case (`North`, `South`, `East`, `West`) |
| `Gender` casing & abbreviation drift (`M`, `F`, `male`, `FEMALE`) | 267 | Standardized to canonical `Male` / `Female` |
| Blank or invalid `Discount` (`< 0` or `> 1`) | 77 | Back-calculated deterministically from `1 - Sales / (Quantity * Unit_Price)` |
| Blank or outlier `Age` (`< 15` or `> 100`, e.g., `-12`, `999`) | 146 | Imputed from valid customer profile or median customer age |
| Blank `Income` values | 245 | Imputed from valid customer profile or median income |
| Blank `Customer_Rating` / `Satisfaction_Level` | 585 | Imputed with median rating / derived satisfaction tier |

## 3. Financial & Star Schema Totals

- **Cleaned Total Sales:** `INR 76,731,189.27`
- **Cleaned Total Cost:** `INR 51,603,306.61`
- **Cleaned Total Profit:** `INR 25,127,882.66`
- **Overall Profit Margin:** `32.75%`
- **Distinct Valid Transactions:** `7,000`
- **Total Units Sold:** `21,068`
- **Returned Transactions (`Returned = Yes`):** `880` (`12.57%`)

### Star Schema Table Row Counts

| Table | Row Count |
| :--- | ---: |
| `dim_date_rows` | 744 |
| `dim_customer_rows` | 1,576 |
| `dim_product_rows` | 25 |
| `dim_geography_rows` | 48 |
| `dim_channel_rows` | 45 |
| `fact_sales_rows` | 7,000 |
