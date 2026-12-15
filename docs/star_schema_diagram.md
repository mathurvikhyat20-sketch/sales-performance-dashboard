# Star Schema & Entity-Relationship Architecture

## 1. End-to-End Pipeline Architecture

```mermaid
flowchart LR
    RAW["Retail Customer Sales CSV<br/>(data/raw/retail_customer_sales_dataset.csv)"] --> PY["Python pandas Pipeline<br/>(src/clean_sales_data.py)"]
    PY --> CLEAN["Cleaned Star-Schema CSVs<br/>(fact_sales + dim_* tables)"]
    PY --> QUAR["Quarantine & Remediation Logs<br/>(duplicates, errors, remediated anomalies)"]
    CLEAN --> LOAD["Oracle SQL*Loader / Python Loader<br/>(sql/load/)"]
    LOAD --> ORA["Oracle Database Star Schema<br/>(DIM_DATE, DIM_CUSTOMER, DIM_PRODUCT,<br/>DIM_GEOGRAPHY, DIM_CHANNEL, FACT_SALES)"]
    ORA --> VIEWS["Oracle Analytical Views & Queries<br/>(GROUP BY, RANK, LAG, ROLLUP)"]
    VIEWS --> PBI["Power BI Dashboard<br/>(KPI Cards, Top 10, Trends, Slicers)"]
    CLEAN -.->|"CSV vs OSQL vs Power BI<br/>Row Count & Total Sales (±0.1%)"| RECON["Reconciliation Engine<br/>(src/reconcile.py)"]
    ORA -.-> RECON
    PBI -.-> RECON
```

---

## 2. Star Schema ER Diagram

The warehouse model follows a **Kimball Star Schema** centered on `FACT_SALES` at the **transaction** grain (`1 row = 1 unique Transaction_ID`), surrounded by five conformed dimensions.

```mermaid
erDiagram
    FACT_SALES {
        NUMBER sales_key PK
        VARCHAR2 transaction_id UK
        NUMBER date_key FK
        NUMBER delivery_date_key FK
        NUMBER customer_key FK
        NUMBER product_key FK
        NUMBER geography_key FK
        NUMBER channel_key FK
        NUMBER unit_price
        NUMBER quantity
        NUMBER discount_rate
        NUMBER sales_amount
        NUMBER cost_amount
        NUMBER profit_amount
        NUMBER customer_rating
        VARCHAR2 satisfaction_level
        CHAR is_returned
    }

    DIM_DATE {
        NUMBER date_key PK
        DATE full_date
        NUMBER year_num
        NUMBER quarter_num
        VARCHAR2 year_quarter
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 year_month
        NUMBER day_of_month
        VARCHAR2 day_name
        CHAR is_weekend
    }

    DIM_CUSTOMER {
        NUMBER customer_key PK
        VARCHAR2 customer_id UK
        VARCHAR2 gender
        NUMBER age
        VARCHAR2 age_group
        NUMBER income
    }

    DIM_PRODUCT {
        NUMBER product_key PK
        VARCHAR2 product_id UK
        VARCHAR2 product_name
        VARCHAR2 category
        NUMBER avg_unit_price
    }

    DIM_GEOGRAPHY {
        NUMBER geography_key PK
        VARCHAR2 country
        VARCHAR2 region
        VARCHAR2 state
        VARCHAR2 city
    }

    DIM_CHANNEL {
        NUMBER channel_key PK
        VARCHAR2 delivery_mode
        VARCHAR2 payment_method
        VARCHAR2 customer_segment
    }

    DIM_DATE ||--o{ FACT_SALES : "date_key (Order Date)"
    DIM_CUSTOMER ||--o{ FACT_SALES : "customer_key"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_key"
    DIM_GEOGRAPHY ||--o{ FACT_SALES : "geography_key"
    DIM_CHANNEL ||--o{ FACT_SALES : "channel_key"
```

---

## 3. Table Grain, Keys & Hierarchies

| Table | Role | Grain | Natural / Business Key | Surrogate Key | Drill-Down Hierarchy (Power BI) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`FACT_SALES`** | Fact | 1 row per unique Transaction | `transaction_id` | `sales_key` | Measures: `sales_amount`, `cost_amount`, `profit_amount`, `quantity` |
| **`DIM_DATE`** | Dimension | 1 row per calendar day | `full_date` (`YYYY-MM-DD`) | `date_key` (`YYYYMMDD`) | `Year` → `Quarter` → `Month` → `Date` |
| **`DIM_PRODUCT`** | Dimension | 1 row per Product | `product_id` | `product_key` | `Category` → `Product Name` |
| **`DIM_GEOGRAPHY`** | Dimension | 1 row per City | `(country, region, state, city)` | `geography_key` | `Region` → `State` → `City` |
| **`DIM_CUSTOMER`** | Dimension | 1 row per Customer | `customer_id` | `customer_key` | `Age Group` / `Gender` |
| **`DIM_CHANNEL`** | Dimension | 1 row per Segment × Delivery × Payment | `(delivery_mode, payment_method, customer_segment)` | `channel_key` | `Customer Segment` / `Delivery Mode` / `Payment Method` |
