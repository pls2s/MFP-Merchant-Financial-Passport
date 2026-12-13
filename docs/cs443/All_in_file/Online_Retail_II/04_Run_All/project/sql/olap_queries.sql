-- ============================================================================
-- CS443 Data Warehousing: OLAP Queries (Q1 - Q8)
-- ผู้จัดทำ: คนที่ 4 (Data Warehouse และ OLAP)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Q1 [Roll-up]: ยอดขายสุทธิรายเดือนและรายไตรมาส (วัน -> เดือน -> ไตรมาส -> ปี)
-- ----------------------------------------------------------------------------
SELECT
    d.year,
    d.quarter,
    d.month_key,
    d.is_full_month,
    ROUND(SUM(CASE WHEN f.is_cancellation = 0 THEN f.line_amount ELSE 0 END), 2) AS gross_sales,
    ROUND(-SUM(CASE WHEN f.is_cancellation = 1 THEN f.line_amount ELSE 0 END), 2) AS cancel_amount,
    ROUND(SUM(f.line_amount), 2) AS net_sales,
    COUNT(DISTINCT CASE WHEN f.is_cancellation = 0 THEN f.invoice END) AS order_count,
    ROUND(
        SUM(CASE WHEN f.is_cancellation = 0 THEN f.line_amount ELSE 0 END) /
        NULLIF(COUNT(DISTINCT CASE WHEN f.is_cancellation = 0 THEN f.invoice END), 0),
        2
    ) AS avg_order_value
FROM fact_sales_line f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_product p ON f.product_key = p.product_key
WHERE p.product_group = 'สินค้า'
GROUP BY d.year,d.quarter,d.month_key,d.is_full_month
UNION ALL
SELECT
    d.year,
    d.quarter,
    NULL AS month_key,
    NULL AS is_full_month,
    ROUND(SUM(CASE WHEN f.is_cancellation = 0 THEN f.line_amount ELSE 0 END), 2) AS gross_sales,
    ROUND(-SUM(CASE WHEN f.is_cancellation = 1 THEN f.line_amount ELSE 0 END), 2) AS cancel_amount,
    ROUND(SUM(f.line_amount), 2) AS net_sales,
    COUNT(DISTINCT CASE WHEN f.is_cancellation = 0 THEN f.invoice END) AS order_count,
    ROUND(
        SUM(CASE WHEN f.is_cancellation = 0 THEN f.line_amount ELSE 0 END) /
        NULLIF(COUNT(DISTINCT CASE WHEN f.is_cancellation = 0 THEN f.invoice END), 0),
        2
    ) AS avg_order_value
FROM fact_sales_line f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_product p ON f.product_key = p.product_key
WHERE p.product_group = 'สินค้า'
GROUP BY d.year,d.quarter
UNION ALL
SELECT
    d.year,
    NULL AS quarter,
    NULL AS month_key,
    NULL AS is_full_month,
    ROUND(SUM(CASE WHEN f.is_cancellation = 0 THEN f.line_amount ELSE 0 END), 2) AS gross_sales,
    ROUND(-SUM(CASE WHEN f.is_cancellation = 1 THEN f.line_amount ELSE 0 END), 2) AS cancel_amount,
    ROUND(SUM(f.line_amount), 2) AS net_sales,
    COUNT(DISTINCT CASE WHEN f.is_cancellation = 0 THEN f.invoice END) AS order_count,
    ROUND(
        SUM(CASE WHEN f.is_cancellation = 0 THEN f.line_amount ELSE 0 END) /
        NULLIF(COUNT(DISTINCT CASE WHEN f.is_cancellation = 0 THEN f.invoice END), 0),
        2
    ) AS avg_order_value
FROM fact_sales_line f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_product p ON f.product_key = p.product_key
WHERE p.product_group = 'สินค้า'
GROUP BY d.year
ORDER BY 1,2,3;

-- Q2 [Window Function]: อันดับสินค้ายอดขายสูงสุด และสัดส่วนยอดขายสะสม (Pareto)
-- ----------------------------------------------------------------------------
WITH product_sales AS (
    SELECT
        p.stock_code,
        p.description,
        SUM(CASE WHEN f.is_cancellation = 0 THEN f.quantity ELSE 0 END) AS gross_quantity,
        SUM(f.quantity) AS net_quantity,
        SUM(f.line_amount) AS net_sales
    FROM fact_sales_line f
    JOIN dim_product p ON f.product_key = p.product_key
    WHERE p.product_group = 'สินค้า'
    GROUP BY p.stock_code, p.description
)
SELECT
    RANK() OVER (ORDER BY net_sales DESC) AS sales_rank,
    stock_code,
    description,
    gross_quantity, net_quantity,
    ROUND(net_sales, 2) AS net_sales,
    ROUND(net_sales * 100.0 / SUM(net_sales) OVER (), 4) AS sales_share_pct,
    ROUND(
        SUM(net_sales) OVER (ORDER BY net_sales DESC, stock_code ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        * 100.0 / SUM(net_sales) OVER (),
        2
    ) AS cumulative_share_pct
FROM product_sales
ORDER BY sales_rank, stock_code;

-- ----------------------------------------------------------------------------
-- Q3 [Customer cohorts]: ลูกค้าใหม่รายเดือน และสัดส่วนยอดขายจากลูกค้าเดิม (เริ่ม 2010-01)
-- ----------------------------------------------------------------------------
WITH valid_customer_sales AS (
    SELECT
        c.customer_id,
        d.month_key,
        f.line_amount
    FROM fact_sales_line f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_product p ON f.product_key = p.product_key
    WHERE p.product_group = 'สินค้า'
      AND f.is_cancellation = 0
      AND c.customer_id IS NOT NULL
),
customer_first_month AS (
    SELECT
        customer_id,
        MIN(month_key) AS first_month_key
    FROM valid_customer_sales
    GROUP BY customer_id
)
SELECT
    v.month_key,
    COUNT(DISTINCT v.customer_id) AS active_customers,
    COUNT(DISTINCT CASE WHEN cf.first_month_key = v.month_key THEN v.customer_id END) AS new_customers,
    COUNT(DISTINCT CASE WHEN cf.first_month_key < v.month_key THEN v.customer_id END) AS returning_customers,
    ROUND(SUM(v.line_amount), 2) AS total_known_customer_gross_sales,
    ROUND(
        SUM(CASE WHEN cf.first_month_key < v.month_key THEN v.line_amount ELSE 0 END) * 100.0 /
        NULLIF(SUM(v.line_amount), 0),
        2
    ) AS returning_sales_pct
FROM valid_customer_sales v
JOIN customer_first_month cf ON v.customer_id = cf.customer_id
WHERE v.month_key >= 201001
GROUP BY v.month_key
ORDER BY v.month_key;

-- ----------------------------------------------------------------------------
-- Q4 [Drill-down]: เปรียบเทียบตลาดต่างประเทศกับ UK (ภาพรวม -> ประเทศ)
-- ----------------------------------------------------------------------------
WITH yearly AS (
 SELECT country_name,country_group,year,
 COUNT(DISTINCT CASE WHEN is_cancellation=0 THEN customer_id END) AS distinct_customers,
 COUNT(DISTINCT CASE WHEN is_cancellation=0 THEN invoice END) AS order_count,
 ROUND(SUM(line_amount),2) AS net_sales,
 ROUND(SUM(CASE WHEN is_cancellation=0 THEN line_amount ELSE 0 END)/NULLIF(COUNT(DISTINCT CASE WHEN is_cancellation=0 THEN invoice END),0),2) AS avg_order_value
 FROM mart_sales WHERE product_group='สินค้า' AND year IN (2010,2011) AND month<=11
 GROUP BY country_name,country_group,year
)
SELECT y.*,ROUND(100.0*(y.net_sales-p.net_sales)/NULLIF(p.net_sales,0),2) AS growth_pct
FROM yearly y LEFT JOIN yearly p ON p.year=y.year-1 AND p.country_name=y.country_name
ORDER BY y.year DESC,y.net_sales DESC;

-- Q5 [Pivot]: คำสั่งซื้อเฉลี่ยต่อวันที่มีรายการ แยกตามวันในสัปดาห์ x ช่วงเวลา
-- ----------------------------------------------------------------------------
WITH active_days_per_dow AS (
    SELECT
        day_of_week_num,
        day_of_week_th,
        COUNT(*) AS active_days
    FROM dim_date
    WHERE has_sales = 1
    GROUP BY day_of_week_num, day_of_week_th
),
orders_by_dow_period AS (
    SELECT
        d.day_of_week_num,
        t.period_of_day,
        COUNT(DISTINCT CASE WHEN f.is_cancellation=0 THEN f.invoice END) AS total_orders, SUM(f.line_amount) AS net
    FROM fact_sales_line f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_time_of_day t ON f.time_key = t.time_key
    JOIN dim_product p ON f.product_key = p.product_key
    WHERE p.product_group = 'สินค้า'
    GROUP BY d.day_of_week_num, t.period_of_day
)
SELECT
    a.day_of_week_num,
    a.day_of_week_th,
    a.active_days,
    ROUND(SUM(o.net)/a.active_days,2) AS avg_net_daily,
    ROUND(SUM(CASE WHEN o.period_of_day='ก่อนเช้า' THEN o.total_orders ELSE 0 END)*1.0/a.active_days,2) AS avg_orders_early,
    ROUND(COALESCE(MAX(CASE WHEN o.period_of_day = 'เช้า (06:00-11:59)' THEN o.total_orders END), 0) * 1.0 / a.active_days, 2) AS avg_orders_morning,
    ROUND(COALESCE(MAX(CASE WHEN o.period_of_day = 'บ่าย (12:00-16:59)' THEN o.total_orders END), 0) * 1.0 / a.active_days, 2) AS avg_orders_afternoon,
    ROUND(COALESCE(MAX(CASE WHEN o.period_of_day = 'เย็น-ค่ำ (17:00-23:59)' THEN o.total_orders END), 0) * 1.0 / a.active_days, 2) AS avg_orders_evening
FROM active_days_per_dow a
LEFT JOIN orders_by_dow_period o ON a.day_of_week_num = o.day_of_week_num
GROUP BY a.day_of_week_num, a.day_of_week_th, a.active_days
ORDER BY a.day_of_week_num;

-- ----------------------------------------------------------------------------
-- Q6 [Dice]: อัตรายกเลิกเฉพาะประเทศหลักในยุโรป x กลุ่มสินค้า x ช่วงปี 2011
-- ----------------------------------------------------------------------------
SELECT
    p.stock_code, co.country_name,
    d.month_key,
    COUNT(DISTINCT CASE WHEN f.is_cancellation = 1 THEN f.invoice END) AS cancel_invoices,
    ROUND(SUM(CASE WHEN f.is_cancellation = 0 THEN f.line_amount ELSE 0 END), 2) AS gross_sales,
    ROUND(-SUM(CASE WHEN f.is_cancellation = 1 THEN f.line_amount ELSE 0 END), 2) AS cancel_amount,
    ROUND(
        (-SUM(CASE WHEN f.is_cancellation = 1 THEN f.line_amount ELSE 0 END)) * 100.0 /
        NULLIF(SUM(CASE WHEN f.is_cancellation = 0 THEN f.line_amount ELSE 0 END), 0),
        2
    ) AS cancel_rate_pct
FROM fact_sales_line f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_country co ON f.country_key = co.country_key
JOIN dim_product p ON f.product_key = p.product_key
WHERE p.product_group = 'สินค้า'
  AND co.country_name IN ('United Kingdom', 'EIRE', 'Germany', 'France', 'Netherlands')
  AND d.month_key BETWEEN 201101 AND 201111
GROUP BY p.stock_code, co.country_name, d.month_key
ORDER BY co.country_name, d.month_key;

-- ----------------------------------------------------------------------------
-- Q7 [Slice + Drill-across + Window LAG]: YoY ยอดขาย UK เทียบตลาด ONS (J596, J4MC)
-- ----------------------------------------------------------------------------
WITH uk_monthly_sales AS (
    SELECT
        d.month_key,
        SUM(f.line_amount) AS uk_net_sales
    FROM fact_sales_line f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_country co ON f.country_key = co.country_key
    JOIN dim_product p ON f.product_key = p.product_key
    WHERE p.product_group = 'สินค้า'
      AND co.country_name = 'United Kingdom'
    GROUP BY d.month_key
),
ons_monthly AS (
    SELECT
        fm.month_key,
        MAX(CASE WHEN mi.indicator_code = 'J596' THEN fm.indicator_value END) AS ons_j596_index,
        MAX(CASE WHEN mi.indicator_code = 'J4MC' THEN fm.indicator_value END) AS ons_j4mc_online_pct
    FROM fact_market_monthly fm
    JOIN dim_market_indicator mi ON fm.indicator_key = mi.indicator_key
    JOIN dim_country co ON fm.country_key = co.country_key
    WHERE co.country_name = 'United Kingdom'
      AND mi.source_name = 'ONS'
    GROUP BY fm.month_key
),
combined AS (
    SELECT
        s.month_key,
        s.uk_net_sales,
        o.ons_j596_index,
        o.ons_j4mc_online_pct,
        LAG(s.uk_net_sales, 12) OVER (ORDER BY s.month_key) AS uk_net_sales_prev_yr,
        LAG(o.ons_j596_index, 12) OVER (ORDER BY s.month_key) AS j596_prev_yr
    FROM uk_monthly_sales s
    JOIN ons_monthly o ON s.month_key = o.month_key
)
SELECT
    month_key,
    ROUND(uk_net_sales, 2) AS uk_net_sales,
    ROUND((uk_net_sales - uk_net_sales_prev_yr) * 100.0 / NULLIF(uk_net_sales_prev_yr, 0), 2) AS uk_sales_yoy_pct,
    ons_j596_index,
    ROUND((ons_j596_index - j596_prev_yr) * 100.0 / NULLIF(j596_prev_yr, 0), 2) AS ons_j596_yoy_pct,
    ROUND(
        ((uk_net_sales - uk_net_sales_prev_yr) * 100.0 / NULLIF(uk_net_sales_prev_yr, 0)) -
        ((ons_j596_index - j596_prev_yr) * 100.0 / NULLIF(j596_prev_yr, 0)),
        2
    ) AS outperformance_pct_pts,
    ons_j4mc_online_pct
FROM combined
WHERE month_key BETWEEN 201012 AND 201111
ORDER BY month_key;

-- ----------------------------------------------------------------------------
-- Q8 [Slice + Drill-across + Window LAG]: ยอดขายลูกค้า UK หักเงินเฟ้อ (Eurostat HICP)
-- ----------------------------------------------------------------------------
WITH uk_sales AS (
    SELECT
        d.month_key,
        SUM(f.line_amount) AS uk_cust_net_sales
    FROM fact_sales_line f
    JOIN dim_date d ON f.date_key = d.date_key
    JOIN dim_country co ON f.country_key = co.country_key
    JOIN dim_customer c ON f.customer_key = c.customer_key
    JOIN dim_product p ON f.product_key = p.product_key
    WHERE p.product_group = 'สินค้า'
      AND co.country_name = 'United Kingdom'
    GROUP BY d.month_key
),
uk_hicp AS (
    SELECT
        fm.month_key,
        fm.indicator_value AS hicp_uk_2015_100
    FROM fact_market_monthly fm
    JOIN dim_market_indicator mi ON fm.indicator_key = mi.indicator_key
    JOIN dim_country co ON fm.country_key = co.country_key
    WHERE co.country_name = 'United Kingdom'
      AND mi.indicator_code = 'CP00'
),
adjusted AS (
    SELECT
        s.month_key,
        s.uk_cust_net_sales AS nominal_sales,
        h.hicp_uk_2015_100,
        (s.uk_cust_net_sales / h.hicp_uk_2015_100) * 100.0 AS real_sales_2015_prices,
        LAG(s.uk_cust_net_sales, 12) OVER (ORDER BY s.month_key) AS nominal_prev_yr,
        LAG((s.uk_cust_net_sales / h.hicp_uk_2015_100) * 100.0, 12) OVER (ORDER BY s.month_key) AS real_prev_yr
    FROM uk_sales s
    JOIN uk_hicp h ON s.month_key = h.month_key
)
SELECT
    month_key,
    ROUND(nominal_sales, 2) AS nominal_uk_cust_sales,
    hicp_uk_2015_100,
    ROUND(real_sales_2015_prices, 2) AS real_uk_cust_sales_2015_gbp,
    ROUND((nominal_sales - nominal_prev_yr) * 100.0 / NULLIF(nominal_prev_yr, 0), 2) AS nominal_yoy_pct,
    ROUND((real_sales_2015_prices - real_prev_yr) * 100.0 / NULLIF(real_prev_yr, 0), 2) AS real_yoy_pct
FROM adjusted
WHERE month_key BETWEEN 201012 AND 201111
ORDER BY month_key;
