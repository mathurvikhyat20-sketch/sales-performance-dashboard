-- ============================================================================
-- 01_create_star_schema.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai / XE
-- Purpose: Idempotent DDL for Retail Customer & Sales Star Schema
-- ============================================================================

BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'FACT_SALES', 'DIM_DATE', 'DIM_CUSTOMER',
            'DIM_PRODUCT', 'DIM_GEOGRAPHY', 'DIM_CHANNEL',
            'ETL_RECONCILIATION_LOG'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS PURGE';
    END LOOP;
END;
/

-- 1. DIM_DATE
CREATE TABLE dim_date (
    date_key       NUMBER(8)     NOT NULL,
    full_date      DATE          NOT NULL,
    year_num       NUMBER(4)     NOT NULL,
    quarter_num    NUMBER(1)     NOT NULL,
    year_quarter   VARCHAR2(7)   NOT NULL,
    month_num      NUMBER(2)     NOT NULL,
    month_name     VARCHAR2(15)  NOT NULL,
    month_short    VARCHAR2(3)   NOT NULL,
    year_month     VARCHAR2(7)   NOT NULL,
    day_of_month   NUMBER(2)     NOT NULL,
    day_name       VARCHAR2(12)  NOT NULL,
    is_weekend     CHAR(1)       NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT uq_dim_date_full UNIQUE (full_date),
    CONSTRAINT chk_dim_date_weekend CHECK (is_weekend IN ('Y', 'N'))
);

-- 2. DIM_CUSTOMER
CREATE TABLE dim_customer (
    customer_key   NUMBER(10)    NOT NULL,
    customer_id    VARCHAR2(30)  NOT NULL,
    gender         VARCHAR2(20)  NOT NULL,
    age            NUMBER(3)     NOT NULL,
    age_group      VARCHAR2(10)  NOT NULL,
    income         NUMBER(14,2)  NOT NULL,
    CONSTRAINT pk_dim_customer PRIMARY KEY (customer_key),
    CONSTRAINT uq_dim_customer_id UNIQUE (customer_id),
    CONSTRAINT chk_dim_customer_age CHECK (age BETWEEN 15 AND 100)
);

-- 3. DIM_PRODUCT
CREATE TABLE dim_product (
    product_key    NUMBER(10)    NOT NULL,
    product_id     VARCHAR2(30)  NOT NULL,
    product_name   VARCHAR2(150) NOT NULL,
    category       VARCHAR2(60)  NOT NULL,
    avg_unit_price NUMBER(10,2)  NOT NULL,
    CONSTRAINT pk_dim_product PRIMARY KEY (product_key),
    CONSTRAINT uq_dim_product_id UNIQUE (product_id),
    CONSTRAINT chk_dim_product_price CHECK (avg_unit_price > 0)
);

-- 4. DIM_GEOGRAPHY
CREATE TABLE dim_geography (
    geography_key  NUMBER(10)    NOT NULL,
    country        VARCHAR2(60)  NOT NULL,
    region         VARCHAR2(40)  NOT NULL,
    state          VARCHAR2(60)  NOT NULL,
    city           VARCHAR2(80)  NOT NULL,
    CONSTRAINT pk_dim_geography PRIMARY KEY (geography_key),
    CONSTRAINT uq_dim_geography_loc UNIQUE (country, region, state, city)
);

-- 5. DIM_CHANNEL (Delivery Mode x Payment Method x Customer Segment)
CREATE TABLE dim_channel (
    channel_key      NUMBER(10)    NOT NULL,
    delivery_mode    VARCHAR2(40)  NOT NULL,
    payment_method   VARCHAR2(40)  NOT NULL,
    customer_segment VARCHAR2(40)  NOT NULL,
    CONSTRAINT pk_dim_channel PRIMARY KEY (channel_key),
    CONSTRAINT uq_dim_channel_combo UNIQUE (delivery_mode, payment_method, customer_segment)
);

-- 6. FACT_SALES
CREATE TABLE fact_sales (
    sales_key          NUMBER(12)    NOT NULL,
    transaction_id     VARCHAR2(32)  NOT NULL,
    date_key           NUMBER(8)     NOT NULL,
    delivery_date_key  NUMBER(8)     NOT NULL,
    customer_key       NUMBER(10)    NOT NULL,
    product_key        NUMBER(10)    NOT NULL,
    geography_key      NUMBER(10)    NOT NULL,
    channel_key        NUMBER(10)    NOT NULL,
    unit_price         NUMBER(12,2)  NOT NULL,
    quantity           NUMBER(6)     NOT NULL,
    discount_rate      NUMBER(5,4)   DEFAULT 0 NOT NULL,
    sales_amount       NUMBER(14,2)  NOT NULL,
    cost_amount        NUMBER(14,2)  NOT NULL,
    profit_amount      NUMBER(14,2)  NOT NULL,
    customer_rating    NUMBER(3,1)   NOT NULL,
    satisfaction_level VARCHAR2(20)  NOT NULL,
    is_returned        CHAR(1)       NOT NULL,
    CONSTRAINT pk_fact_sales PRIMARY KEY (sales_key),
    CONSTRAINT uq_fact_txn_id UNIQUE (transaction_id),
    CONSTRAINT fk_fact_order_date    FOREIGN KEY (date_key)          REFERENCES dim_date(date_key),
    CONSTRAINT fk_fact_delivery_date FOREIGN KEY (delivery_date_key) REFERENCES dim_date(date_key),
    CONSTRAINT fk_fact_customer      FOREIGN KEY (customer_key)      REFERENCES dim_customer(customer_key),
    CONSTRAINT fk_fact_product       FOREIGN KEY (product_key)       REFERENCES dim_product(product_key),
    CONSTRAINT fk_fact_geography     FOREIGN KEY (geography_key)     REFERENCES dim_geography(geography_key),
    CONSTRAINT fk_fact_channel       FOREIGN KEY (channel_key)       REFERENCES dim_channel(channel_key),
    CONSTRAINT chk_fact_sales_pos    CHECK (sales_amount > 0),
    CONSTRAINT chk_fact_qty_pos      CHECK (quantity > 0),
    CONSTRAINT chk_fact_disc_rng     CHECK (discount_rate BETWEEN 0 AND 1),
    CONSTRAINT chk_fact_returned     CHECK (is_returned IN ('Y', 'N'))
);

-- Indexes on Foreign Keys & common slicing columns
CREATE INDEX idx_fact_date      ON fact_sales (date_key);
CREATE INDEX idx_fact_product   ON fact_sales (product_key);
CREATE INDEX idx_fact_geography ON fact_sales (geography_key);
CREATE INDEX idx_fact_channel   ON fact_sales (channel_key);
CREATE INDEX idx_fact_customer  ON fact_sales (customer_key);

-- 7. ETL_RECONCILIATION_LOG
CREATE TABLE etl_reconciliation_log (
    run_id          NUMBER GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    run_timestamp   TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    source_layer    VARCHAR2(40)  NOT NULL,
    row_count       NUMBER(12)    NOT NULL,
    total_sales     NUMBER(14,2)  NOT NULL,
    total_profit    NUMBER(14,2)  NOT NULL,
    status          VARCHAR2(20)  NOT NULL
);
