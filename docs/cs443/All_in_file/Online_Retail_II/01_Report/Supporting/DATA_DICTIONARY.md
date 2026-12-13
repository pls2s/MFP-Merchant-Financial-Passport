# ภาคผนวก ค · พจนานุกรมข้อมูล
คีย์มิติ −1 หมายถึงไม่ทราบค่า วันใช้ YYYYMMDD เดือนใช้ YYYYMM ชั่วโมงใช้ 0–23 คีย์ในแบบจำลองตรวจด้วย SQL ในขั้นกระทบยอด

## dim_country

| คอลัมน์ | SQLite | ความหมาย |
|---|---|---|
| country_key | INTEGER | คีย์ประจำแถว |
| country_name | TEXT | ชื่อประเทศ |
| eurostat_geo | TEXT | รหัสประเทศ Eurostat |
| country_group | TEXT | กลุ่มตลาด |

## dim_customer

| คอลัมน์ | SQLite | ความหมาย |
|---|---|---|
| customer_key | INTEGER | คีย์ประจำแถว |
| customer_id | REAL | รหัสลูกค้าต้นทาง |
| country | TEXT | ประเทศตามเวอร์ชันลูกค้า |
| valid_from | TEXT | เริ่มใช้ รวมขอบต้น |
| valid_to | TEXT | หมดอายุ ไม่รวมขอบปลาย |
| is_current | INTEGER | 1 สำหรับเวอร์ชันล่าสุด |

## dim_date

| คอลัมน์ | SQLite | ความหมาย |
|---|---|---|
| date_key | INTEGER | คีย์ประจำแถว |
| full_date | TEXT | วันที่ออกบิล |
| year | INTEGER | ปี ค.ศ. |
| quarter | INTEGER | ไตรมาส |
| month | INTEGER | เดือน 1–12 |
| month_key | INTEGER | เชื่อม dim_month |
| day | INTEGER | วันที่ในเดือน |
| day_of_week_num | INTEGER | จันทร์ 1 ถึงอาทิตย์ 7 |
| day_of_week_th | TEXT | ชื่อวันภาษาไทย |
| is_full_month | INTEGER | 0 สำหรับเดือนสุดท้ายที่ข้อมูลไม่ครบ |
| has_sales | INTEGER | มีรายการใน Fact |

## dim_market_indicator

| คอลัมน์ | SQLite | ความหมาย |
|---|---|---|
| indicator_key | INTEGER | คีย์ประจำแถว |
| source_name | TEXT | หน่วยงานเจ้าของข้อมูล |
| indicator_code | TEXT | รหัสชุดดัชนี |
| indicator_name | TEXT | ชื่อตัวชี้วัด |
| unit | TEXT | หน่วยของตัวชี้วัด |
| seasonal_adjustment | TEXT | สถานะปรับฤดูกาล |
| geographic_coverage | TEXT | ขอบเขตพื้นที่ |

## dim_month

| คอลัมน์ | SQLite | ความหมาย |
|---|---|---|
| month_key | INTEGER | คีย์ประจำแถว |
| year | INTEGER | ปี ค.ศ. |
| quarter | INTEGER | ไตรมาส |
| month | INTEGER | เดือน 1–12 |
| is_full_month | INTEGER | 0 สำหรับเดือนสุดท้ายที่ข้อมูลไม่ครบ |
| month_label | TEXT | ปี-เดือน |

## dim_product

| คอลัมน์ | SQLite | ความหมาย |
|---|---|---|
| product_key | INTEGER | คีย์ประจำแถว |
| stock_code | TEXT | รหัสสินค้าต้นทาง |
| description | TEXT | ชื่อหลักของสินค้า |
| product_group | TEXT | กลุ่มสำหรับแยก KPI |

## dim_time_of_day

| คอลัมน์ | SQLite | ความหมาย |
|---|---|---|
| time_key | INTEGER | คีย์ประจำแถว |
| hour_label | TEXT | ชั่วโมงที่บันทึก |
| period_of_day | TEXT | กลุ่มเวลา |

## fact_market_monthly

| คอลัมน์ | SQLite | ความหมาย |
|---|---|---|
| market_monthly_key | INTEGER | คีย์ประจำแถว |
| month_key | INTEGER | เชื่อม dim_month |
| country_key | INTEGER | เชื่อม dim_country |
| indicator_key | INTEGER | เชื่อม dim_market_indicator |
| indicator_value | REAL | ค่าตามหน่วยใน dim_market_indicator |

## fact_sales_line

| คอลัมน์ | SQLite | ความหมาย |
|---|---|---|
| sales_line_key | INTEGER | คีย์ประจำแถว |
| source_sheet | TEXT | ชีตต้นทาง |
| source_row | INTEGER | เลขแถวใน Excel |
| invoice | TEXT | เลขใบแจ้งหนี้ |
| date_key | INTEGER | เชื่อม dim_date |
| time_key | INTEGER | เชื่อม dim_time_of_day |
| product_key | INTEGER | เชื่อม dim_product |
| country_key | INTEGER | เชื่อม dim_country |
| quantity | INTEGER | จำนวนชิ้นแบบมีเครื่องหมาย |
| unit_price | REAL | ราคาต่อหน่วย GBP |
| line_amount | REAL | จำนวนคูณราคา GBP |
| is_cancellation | INTEGER | 1 สำหรับใบ C |
| customer_key | INTEGER | เชื่อม dim_customer |
