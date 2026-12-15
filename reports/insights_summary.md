# Executive Insights Summary — Sales Performance Dashboard

## 1. Headline KPI Snapshot

| KPI | Value |
| :--- | ---: |
| **Total Sales** | INR 76,731,189.27 |
| **Total Profit** | INR 25,127,882.66 |
| **Profit Margin %** | 32.75% |
| **Total Transactions** | 7,000 |
| **Average Order Value (AOV)** | INR 10,961.60 |
| **Total Units Sold** | 21,068 |
| **Product Return Rate** | 12.57% (880 orders) |

## 2. Key Commercial Findings

1. **Regional Performance:** **East** leads all territories with **INR 20,018,192.35** (26.09% share, 33.01% margin), while **North** generates **INR 18,063,891.81** (23.54% share).
2. **Category & SKU Concentration:** **Electronics** dominates revenue at **INR 37,639,557.39** (32.82% margin). The #1 individual SKU is **LED Monitor** (`PROD-007`) at **INR 7,859,851.28** across **1,204** units.
3. **Fulfillment & Payment Mix:** **Standard** delivery drives **61.25%** of revenue (**INR 46,995,718.32**), and **Cash on Delivery** is the top payment rail (**21.21%** share).
4. **Monthly Peak & Seasonality:** Peak monthly revenue occurred in **2024-10** (**INR 3,857,735.51**), compared to the trough in **2024-06** (**INR 2,322,091.44**).

## 3. Delivery Mode & Category Breakdown

### Sales by Delivery Mode

| Delivery Mode | Total Sales | Share % | Orders |
| :--- | ---: | ---: | ---: |
| Standard | INR 46,995,718.32 | 61.25% | 4,249 |
| Express | INR 21,716,641.57 | 28.30% | 2,055 |
| Same-Day | INR 8,018,829.38 | 10.45% | 696 |

### Sales by Product Category

| Category | Total Sales | Total Profit | Margin % | Units |
| :--- | ---: | ---: | ---: | ---: |
| Electronics | INR 37,639,557.39 | INR 12,352,219.50 | 32.82% | 5,974 |
| Furniture | INR 26,057,893.88 | INR 8,547,604.77 | 32.80% | 2,961 |
| Clothing | INR 7,781,680.39 | INR 2,521,027.84 | 32.40% | 4,563 |
| Grocery | INR 2,685,875.10 | INR 874,840.19 | 32.57% | 5,087 |
| Office Supplies | INR 2,566,182.51 | INR 832,190.36 | 32.43% | 2,483 |

## 4. Recommended Actions

1. **Expand North Territory Penetration:** Replicate top-performing Electronics & Furniture promotions from **East** across **North** hubs.
2. **Return Rate Reduction:** Investigate the 12.57% return rate (`880` transactions) by Product Category and Delivery Mode to protect net realized profit.
3. **Upstream Schema Validation:** Enforce canonical Region/Gender enums, ISO dates, and `[0, 1]` Discount bounds at checkout/POS to eliminate the anomalies remediated in ETL.
