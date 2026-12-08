# Star Schema & Entity-Relationship Architecture

## 1. End-to-End Pipeline Architecture

```mermaid
flowchart LR
    RAW["Kaggle Retail Sales CSV<br/>(data/raw/retail_sales_raw.csv)"] --> PY["Python pandas Pipeline<br/>(src/clean_sales_data.py)"]
    PY --> CLEAN["Cleaned Star-Schema CSVs<br/>(fact_sales + dim_* tables)"]
    PY --> QUAR["Quarantine & Audit Logs<br/>(duplicates, errors, DQ report)"]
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

The warehouse model follows a **Kimball Star Schema** centered on `FACT_SALES` at the **order line-item** grain (`1 row = 1 Product within 1 Order`), surrounded by five conformed dimensions.

```mermaid
erDiagram
    FACT_SALES {
        NUMBER sales_key PK
        VARCHAR2 order_id
        NUMBER date_key FK
        NUMBER ship_date_key FK
        NUMBER customer_key FK
        NUMBER product_key FK
        NUMBER geography_key FK
        NUMBER channel_key FK
        NUMBER unit_price
        NUMBER quantity
        NUMBER discount_rate
        NUMBER sales_amount
        NUMBER profit_amount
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
        VARCHAR2 customer_name
        VARCHAR2 segment
    }

    DIM_PRODUCT {
        NUMBER product_key PK
        VARCHAR2 product_id UK
        VARCHAR2 product_name
        VARCHAR2 category
        VARCHAR2 sub_category
        NUMBER list_unit_price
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
        VARCHAR2 channel_name UK
        VARCHAR2 channel_group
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
| **`FACT_SALES`** | Fact | 1 row per Order Line (`Order_ID` + `Product_ID`) | `(order_id, product_id)` | `sales_key` (`IDENTITY`) | N/A (measures: `sales_amount`, `profit_amount`, `quantity`) |
| **`DIM_DATE`** | Dimension | 1 row per calendar day | `full_date` (`YYYY-MM-DD`) | `date_key` (`YYYYMMDD` integer) | `Year` → `Quarter` → `Month` → `Date` |
| **`DIM_PRODUCT`** | Dimension | 1 row per SKU | `product_id` | `product_key` | `Category` → `Sub-Category` → `Product Name` |
| **`DIM_GEOGRAPHY`** | Dimension | 1 row per unique Country/Region/State/City | `(country, region, state, city)` | `geography_key` | `Region` → `State` → `City` |
| **`DIM_CUSTOMER`** | Dimension | 1 row per Customer (includes `CUST-UNKNOWN`) | `customer_id` | `customer_key` | `Segment` → `Customer Name` |
| **`DIM_CHANNEL`** | Dimension | 1 row per Sales Channel | `channel_name` | `channel_key` | `Channel Group` → `Channel Name` |

### Why Star Schema over Single Flat Table?
1. **Eliminates Redundancy:** Product attributes (`Category`, `Sub_Category`), Geography (`Region`, `State`, `City`), and Customer attributes are stored once per entity rather than repeated across thousands of fact rows.
2. **Consistent Slicer Behavior:** Single-direction `1:Many` relationships from dimensions to `FACT_SALES` prevent ambiguous filter propagation in Power BI and simplify `Region`, `Category`, `Sales Channel`, and `Date` slicing.
3. **Predictable `DIM_DATE` Time Intelligence:** A dedicated contiguous calendar dimension enables accurate MoM/YoY DAX measures and SQL `LAG()` window comparisons without missing-date gaps.
