-- ============================================================================
-- dim_tables.sql (SQL*Loader reference + dimension load order)
-- Load dimensions BEFORE fact_sales to satisfy Foreign Key constraints:
--   1. dim_date.csv       -> DIM_DATE
--   2. dim_customer.csv   -> DIM_CUSTOMER
--   3. dim_product.csv    -> DIM_PRODUCT
--   4. dim_geography.csv  -> DIM_GEOGRAPHY
--   5. dim_channel.csv    -> DIM_CHANNEL
--   6. fact_sales.csv     -> FACT_SALES
--
-- For automated Python loading via python-oracledb, run:
--   uv run python sql/load/oracle_bulk_loader.py --dsn "//localhost:1521/XEPDB1" --user sales_dw
-- ============================================================================
OPTIONS (SKIP=1, ERRORS=0)
LOAD DATA
INFILE 'data/cleaned/dim_date.csv'
TRUNCATE
INTO TABLE dim_date
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
(
    date_key     INTEGER EXTERNAL,
    full_date    DATE "YYYY-MM-DD",
    year_num     INTEGER EXTERNAL,
    quarter_num  INTEGER EXTERNAL,
    year_quarter CHAR(7),
    month_num    INTEGER EXTERNAL,
    month_name   CHAR(15),
    month_short  CHAR(3),
    year_month   CHAR(7),
    day_of_month INTEGER EXTERNAL,
    day_name     CHAR(12),
    is_weekend   CHAR(1)
)
