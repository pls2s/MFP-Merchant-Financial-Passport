CREATE VIEW clean_sales AS SELECT s.*,
        MIN(invoice_date) OVER (PARTITION BY invoice) AS invoice_date_clean
        FROM stg_uci_sales s WHERE NOT EXISTS (
        SELECT 1 FROM err_sales e WHERE e.source_sheet=s.source_sheet AND e.source_row=s.source_row);
CREATE VIEW mart_sales AS
        SELECT
            f.sales_line_key,
            f.invoice,
            d.date_key,
            d.full_date,
            d.year,
            d.quarter,
            d.month,
            d.month_key,
            d.day_of_week_num,
            d.day_of_week_th,
            d.is_full_month,
            t.time_key,
            t.hour_label,
            t.period_of_day,
            p.product_key,
            p.stock_code,
            p.description AS product_description,
            p.product_group,
            c.customer_key,
            c.customer_id,
            co.country_key,
            co.country_name,
            co.country_group,
            f.quantity,
            f.unit_price,
            f.line_amount,
            f.is_cancellation
        FROM fact_sales_line f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_time_of_day t ON f.time_key = t.time_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_country co ON f.country_key = co.country_key
        WHERE p.product_group = 'สินค้า';
CREATE TABLE "stg_uci_sales" (
"invoice" TEXT,
  "stock_code" TEXT,
  "description" TEXT,
  "quantity" INTEGER,
  "invoice_date" TEXT,
  "price" REAL,
  "customer_id" INTEGER,
  "country" TEXT,
  "source_system" TEXT,
  "source_file" TEXT,
  "source_sheet" TEXT,
  "source_row" INTEGER
);
CREATE TABLE "stg_eurostat" (
"dataset" TEXT,
  "indicator_code" TEXT,
  "unit" TEXT,
  "s_adj" TEXT,
  "geo" TEXT,
  "period" TEXT,
  "value" REAL,
  "status_flag" TEXT,
  "source_system" TEXT,
  "source_file" TEXT
);
CREATE TABLE "stg_ons" (
"series_id" TEXT,
  "period" TEXT,
  "value" REAL,
  "source_system" TEXT,
  "source_file" TEXT
);
CREATE TABLE "dq_log" (
"log_id" INTEGER,
  "run_timestamp" TEXT,
  "rule_id" TEXT,
  "dimension" TEXT,
  "rule_description" TEXT,
  "affected_rows" INTEGER,
  "action_taken" TEXT,
  "reason" TEXT
);
CREATE TABLE "quarantine_uci_sales" (
"invoice" TEXT,
  "stock_code" TEXT,
  "description" TEXT,
  "quantity" INTEGER,
  "invoice_date" TEXT,
  "price" REAL,
  "customer_id" INTEGER,
  "country" TEXT,
  "source_system" TEXT,
  "source_file" TEXT,
  "source_sheet" TEXT,
  "source_row" INTEGER,
  "rule_id" TEXT,
  "quarantine_reason" TEXT
);
CREATE TABLE "err_sales" (
"invoice" TEXT,
  "stock_code" TEXT,
  "description" TEXT,
  "quantity" INTEGER,
  "invoice_date" TEXT,
  "price" REAL,
  "customer_id" INTEGER,
  "country" TEXT,
  "source_system" TEXT,
  "source_file" TEXT,
  "source_sheet" TEXT,
  "source_row" INTEGER,
  "rule_id" TEXT,
  "quarantine_reason" TEXT
);
CREATE TABLE "dim_date" (
"date_key" INTEGER,
  "full_date" TEXT,
  "year" INTEGER,
  "quarter" INTEGER,
  "month" INTEGER,
  "month_key" INTEGER,
  "day" INTEGER,
  "day_of_week_num" INTEGER,
  "day_of_week_th" TEXT,
  "is_full_month" INTEGER,
  "has_sales" INTEGER
);
CREATE TABLE "dim_month" (
"month_key" INTEGER,
  "year" INTEGER,
  "quarter" INTEGER,
  "month" INTEGER,
  "is_full_month" INTEGER,
  "month_label" TEXT
);
CREATE TABLE "dim_time_of_day" (
"time_key" INTEGER,
  "hour_label" TEXT,
  "period_of_day" TEXT
);
CREATE TABLE "dim_country" (
"country_key" INTEGER,
  "country_name" TEXT,
  "eurostat_geo" TEXT,
  "country_group" TEXT
);
CREATE TABLE "dim_market_indicator" (
"indicator_key" INTEGER,
  "source_name" TEXT,
  "indicator_code" TEXT,
  "indicator_name" TEXT,
  "unit" TEXT,
  "seasonal_adjustment" TEXT,
  "geographic_coverage" TEXT
);
CREATE TABLE "ref_stock_code_group" (
"stock_code" TEXT,
  "primary_description" TEXT,
  "product_group" TEXT
);
CREATE TABLE "dim_product" (
"product_key" INTEGER,
  "stock_code" TEXT,
  "description" TEXT,
  "product_group" TEXT
);
CREATE TABLE "dim_customer" (
"customer_key" INTEGER,
  "customer_id" REAL,
  "country" TEXT,
  "valid_from" TEXT,
  "valid_to" TEXT,
  "is_current" INTEGER
);
CREATE TABLE "fact_sales_line" (
"sales_line_key" INTEGER,
  "source_sheet" TEXT,
  "source_row" INTEGER,
  "invoice" TEXT,
  "date_key" INTEGER,
  "time_key" INTEGER,
  "product_key" INTEGER,
  "country_key" INTEGER,
  "quantity" INTEGER,
  "unit_price" REAL,
  "line_amount" REAL,
  "is_cancellation" INTEGER,
  "customer_key" INTEGER
);
CREATE TABLE "fact_market_monthly" (
"market_monthly_key" INTEGER,
  "month_key" INTEGER,
  "country_key" INTEGER,
  "indicator_key" INTEGER,
  "indicator_value" REAL
);
CREATE TABLE agg_sales_month_country_product_group(
  month_key INT,
  country_key INT,
  product_group TEXT,
  line_count,
  gross_quantity,
  net_quantity,
  gross_sales,
  cancel_amount,
  net_sales
);
CREATE INDEX "ix_dq_log_log_id"ON "dq_log" ("log_id");
CREATE UNIQUE INDEX err_origin ON err_sales(source_sheet,source_row);
CREATE UNIQUE INDEX ux_date ON dim_date(date_key);
CREATE UNIQUE INDEX ux_month ON dim_month(month_key);
CREATE UNIQUE INDEX ux_time ON dim_time_of_day(time_key);
CREATE UNIQUE INDEX ux_product ON dim_product(product_key);
CREATE UNIQUE INDEX ux_customer ON dim_customer(customer_key);
CREATE UNIQUE INDEX ux_country ON dim_country(country_key);
CREATE UNIQUE INDEX ux_indicator ON dim_market_indicator(indicator_key);