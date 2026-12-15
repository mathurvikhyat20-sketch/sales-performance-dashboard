-- ============================================================================
-- 03_analytical_views.sql
-- Target RDBMS: Oracle Database 19c / 21c / 23ai / XE
-- Purpose: Star-Schema reporting views for Power BI & BI consumption
-- ============================================================================

-- 1. Denormalized Star-Schema Analytical View
CREATE OR REPLACE VIEW vw_sales_detail AS
SELECT
    f.sales_key,
    f.transaction_id,
    d.full_date          AS order_date,
    d.year_num           AS order_year,
    d.quarter_num        AS order_quarter,
    d.year_quarter,
    d.month_num          AS order_month_num,
    d.month_name         AS order_month_name,
    d.year_month,
    dd.full_date         AS delivery_date,
    c.customer_id,
    c.gender,
    c.age,
    c.age_group,
    c.income,
    g.country,
    g.region,
    g.state,
    g.city,
    ch.delivery_mode,
    ch.payment_method,
    ch.customer_segment,
    p.product_id,
    p.product_name,
    p.category,
    f.unit_price,
    f.quantity,
    f.discount_rate,
    f.sales_amount,
    f.cost_amount,
    f.profit_amount,
    f.customer_rating,
    f.satisfaction_level,
    f.is_returned
FROM fact_sales f
JOIN dim_date      d  ON f.date_key          = d.date_key
JOIN dim_date      dd ON f.delivery_date_key = dd.date_key
JOIN dim_customer  c  ON f.customer_key      = c.customer_key
JOIN dim_product   p  ON f.product_key       = p.product_key
JOIN dim_geography g  ON f.geography_key     = g.geography_key
JOIN dim_channel   ch ON f.channel_key       = ch.channel_key;

-- 2. Executive KPI Summary View
CREATE OR REPLACE VIEW vw_executive_kpi_summary AS
SELECT
    COUNT(*)                                                                  AS total_transactions,
    COUNT(DISTINCT transaction_id)                                            AS distinct_transactions,
    ROUND(SUM(sales_amount), 2)                                               AS total_sales,
    ROUND(SUM(cost_amount), 2)                                                AS total_cost,
    ROUND(SUM(profit_amount), 2)                                              AS total_profit,
    ROUND(SUM(profit_amount) / NULLIF(SUM(sales_amount), 0) * 100, 2)         AS profit_margin_pct,
    ROUND(SUM(sales_amount) / NULLIF(COUNT(DISTINCT transaction_id), 0), 2)   AS avg_order_value,
    SUM(quantity)                                                             AS total_units_sold,
    ROUND(AVG(discount_rate) * 100, 2)                                        AS avg_discount_pct,
    ROUND(SUM(CASE WHEN is_returned = 'Y' THEN 1 ELSE 0 END) / COUNT(*) * 100, 2) AS return_rate_pct
FROM fact_sales;

-- 3. Monthly Sales Trend with MoM Growth % & YTD Running Total
CREATE OR REPLACE VIEW vw_monthly_trend AS
WITH monthly_base AS (
    SELECT
        d.year_num,
        d.month_num,
        d.year_month,
        ROUND(SUM(f.sales_amount), 2)     AS total_sales,
        ROUND(SUM(f.profit_amount), 2)    AS total_profit,
        COUNT(DISTINCT f.transaction_id)  AS total_orders,
        SUM(f.quantity)                   AS total_units
    FROM fact_sales f
    JOIN dim_date d ON f.date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.year_month
)
SELECT
    year_num,
    month_num,
    year_month,
    total_sales,
    total_profit,
    total_orders,
    total_units,
    LAG(total_sales) OVER (ORDER BY year_month) AS prior_month_sales,
    ROUND(
        (total_sales - LAG(total_sales) OVER (ORDER BY year_month))
        / NULLIF(LAG(total_sales) OVER (ORDER BY year_month), 0) * 100,
        2
    ) AS mom_growth_pct,
    SUM(total_sales) OVER (
        PARTITION BY year_num
        ORDER BY month_num
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS ytd_running_sales
FROM monthly_base
ORDER BY year_month;

-- 4. Top 10 Products View (Global Rank + Contribution %)
CREATE OR REPLACE VIEW vw_top10_products AS
WITH product_totals AS (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        ROUND(SUM(f.sales_amount), 2)    AS total_sales,
        ROUND(SUM(f.profit_amount), 2)   AS total_profit,
        SUM(f.quantity)                  AS total_units,
        COUNT(DISTINCT f.transaction_id) AS order_count
    FROM fact_sales f
    JOIN dim_product p ON f.product_key = p.product_key
    GROUP BY p.product_id, p.product_name, p.category
),
ranked_products AS (
    SELECT
        product_id,
        product_name,
        category,
        total_sales,
        total_profit,
        total_units,
        order_count,
        RANK() OVER (ORDER BY total_sales DESC, product_id ASC)       AS sales_rank,
        DENSE_RANK() OVER (ORDER BY total_sales DESC, product_id ASC) AS dense_sales_rank,
        ROUND(total_sales / SUM(total_sales) OVER () * 100, 2)        AS revenue_share_pct
    FROM product_totals
)
SELECT *
FROM ranked_products
WHERE sales_rank <= 10;

-- 5. Regional & Delivery Performance View
CREATE OR REPLACE VIEW vw_regional_performance AS
SELECT
    g.region,
    ch.delivery_mode,
    COUNT(DISTINCT f.transaction_id)                                          AS total_orders,
    SUM(f.quantity)                                                           AS total_units,
    ROUND(SUM(f.sales_amount), 2)                                             AS total_sales,
    ROUND(SUM(f.profit_amount), 2)                                            AS total_profit,
    ROUND(SUM(f.profit_amount) / NULLIF(SUM(f.sales_amount), 0) * 100, 2)     AS profit_margin_pct,
    ROUND(SUM(f.sales_amount) / SUM(SUM(f.sales_amount)) OVER () * 100, 2)    AS pct_of_company_sales
FROM fact_sales f
JOIN dim_geography g  ON f.geography_key = g.geography_key
JOIN dim_channel   ch ON f.channel_key   = ch.channel_key
GROUP BY g.region, ch.delivery_mode;
