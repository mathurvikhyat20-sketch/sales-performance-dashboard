-- ============================================================================
-- fact_sales.ctl
-- Oracle SQL*Loader Control File for FACT_SALES
-- Usage:
--   sqlldr userid=user/pass@//host:1521/service control=sql/load/fact_sales.ctl log=fact_sales.log
-- ============================================================================
OPTIONS (SKIP=1, ERRORS=0, DIRECT=TRUE)
LOAD DATA
INFILE 'data/cleaned/fact_sales.csv'
TRUNCATE
INTO TABLE fact_sales
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    sales_key          INTEGER EXTERNAL,
    transaction_id     CHAR(32),
    date_key           INTEGER EXTERNAL,
    delivery_date_key  INTEGER EXTERNAL,
    customer_key       INTEGER EXTERNAL,
    product_key        INTEGER EXTERNAL,
    geography_key      INTEGER EXTERNAL,
    channel_key        INTEGER EXTERNAL,
    unit_price         DECIMAL EXTERNAL,
    quantity           INTEGER EXTERNAL,
    discount_rate      DECIMAL EXTERNAL,
    sales_amount       DECIMAL EXTERNAL,
    cost_amount        DECIMAL EXTERNAL,
    profit_amount      DECIMAL EXTERNAL,
    customer_rating    DECIMAL EXTERNAL,
    satisfaction_level CHAR(20),
    is_returned        CHAR(1)
)
