-- ============================================================================
-- 04_business_and_reconciliation_queries.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai / XE
-- Purpose: Core analytical SQL (JOIN, GROUP BY, ROLLUP, Window Functions) &
--          Cross-System Reconciliation Verification Queries
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Q1. Cross-System Reconciliation Check (Compare against Cleaned CSV & Power BI)
-- ----------------------------------------------------------------------------
SELECT
    'ORACLE_FACT_SALES'                                             AS source_layer,
    COUNT(*)                                                        AS row_count,
    ROUND(SUM(sales_amount), 2)                                     AS total_sales,
    ROUND(SUM(profit_amount), 2)                                    AS total_profit,
    COUNT(DISTINCT order_id)                                        AS distinct_orders,
    SUM(quantity)                                                   AS total_units
FROM fact_sales;

-- ----------------------------------------------------------------------------
-- Q2. Data Quality & Integrity Checks (Nulls, Negatives, Orphan Foreign Keys)
-- ----------------------------------------------------------------------------
SELECT
    SUM(CASE WHEN sales_amount <= 0 OR sales_amount IS NULL THEN 1 ELSE 0 END) AS bad_sales_rows,
    SUM(CASE WHEN quantity <= 0 OR quantity IS NULL THEN 1 ELSE 0 END)         AS bad_qty_rows,
    SUM(CASE WHEN order_id IS NULL THEN 1 ELSE 0 END)                          AS null_order_rows
FROM fact_sales;

-- Check for duplicate (order_id, product_key) combinations
SELECT order_id, product_key, COUNT(*) AS dup_count
FROM fact_sales
GROUP BY order_id, product_key
HAVING COUNT(*) > 1;

-- ----------------------------------------------------------------------------
-- Q3. Top 10 Products Overall (Window Function RANK + Revenue Share)
-- ----------------------------------------------------------------------------
SELECT
    sales_rank,
    product_id,
    product_name,
    category,
    total_sales,
    total_profit,
    total_units,
    revenue_share_pct
FROM vw_top10_products
ORDER BY sales_rank;

-- ----------------------------------------------------------------------------
-- Q4. Top 3 Products per Region (Partitioned Window Function for Region Slicer)
-- ----------------------------------------------------------------------------
WITH region_product_sales AS (
    SELECT
        g.region,
        p.product_id,
        p.product_name,
        p.category,
        ROUND(SUM(f.sales_amount), 2) AS total_sales,
        SUM(f.quantity)               AS total_units
    FROM fact_sales f
    JOIN dim_geography g ON f.geography_key = g.geography_key
    JOIN dim_product   p ON f.product_key   = p.product_key
    GROUP BY g.region, p.product_id, p.product_name, p.category
),
ranked_by_region AS (
    SELECT
        region,
        product_id,
        product_name,
        category,
        total_sales,
        total_units,
        RANK() OVER (PARTITION BY region ORDER BY total_sales DESC, product_id ASC) AS region_rank
    FROM region_product_sales
)
SELECT region, region_rank, product_id, product_name, category, total_sales, total_units
FROM ranked_by_region
WHERE region_rank <= 3
ORDER BY region, region_rank;

-- ----------------------------------------------------------------------------
-- Q5. Monthly Revenue Trend with MoM Growth % & 3-Month Rolling Average
-- ----------------------------------------------------------------------------
SELECT
    year_month,
    total_sales,
    prior_month_sales,
    mom_growth_pct,
    ROUND(
        AVG(total_sales) OVER (
            ORDER BY year_month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_3m_avg_sales,
    ytd_running_sales
FROM vw_monthly_trend
ORDER BY year_month;

-- ----------------------------------------------------------------------------
-- Q6. Region x Category Hierarchical Totals (GROUP BY ROLLUP)
-- ----------------------------------------------------------------------------
SELECT
    NVL(g.region, 'ALL REGIONS')     AS region,
    NVL(p.category, 'ALL CATEGORIES') AS category,
    COUNT(DISTINCT f.order_id)        AS total_orders,
    SUM(f.quantity)                   AS total_units,
    ROUND(SUM(f.sales_amount), 2)     AS total_sales,
    ROUND(SUM(f.profit_amount), 2)    AS total_profit,
    ROUND(SUM(f.profit_amount) / NULLIF(SUM(f.sales_amount), 0) * 100, 2) AS margin_pct
FROM fact_sales f
JOIN dim_geography g ON f.geography_key = g.geography_key
JOIN dim_product   p ON f.product_key   = p.product_key
GROUP BY ROLLUP(g.region, p.category)
ORDER BY GROUPING(g.region), g.region, GROUPING(p.category), total_sales DESC;

-- ----------------------------------------------------------------------------
-- Q7. Region Slicer Reconciliation Check (Sum of Regions == Grand Total)
-- ----------------------------------------------------------------------------
WITH region_totals AS (
    SELECT
        g.region,
        COUNT(*)                    AS region_rows,
        ROUND(SUM(f.sales_amount), 2) AS region_sales
    FROM fact_sales f
    JOIN dim_geography g ON f.geography_key = g.geography_key
    GROUP BY g.region
)
SELECT
    region,
    region_rows,
    region_sales,
    SUM(region_rows)  OVER () AS sum_all_region_rows,
    SUM(region_sales) OVER () AS sum_all_region_sales
FROM region_totals
ORDER BY region_sales DESC;
