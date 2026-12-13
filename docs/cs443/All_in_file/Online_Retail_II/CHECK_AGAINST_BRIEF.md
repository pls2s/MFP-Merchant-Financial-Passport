# หลักฐานตามโจทย์ 10 ขั้น

ดาวน์โหลดจาก GitHub แล้วแตก cs443_dw.db.zip ใน 03_Warehouse_Results ก่อนเปิดฐานข้อมูล

| ขั้น | หลักฐานในแพ็กเกจ |
| --- | --- |
| 1 Business Requirements | รายงานบท 1 ระบุผู้จัดการฝ่ายขายและการตลาด คำถาม Q1–Q8 พร้อม Bus Matrix |
| 2 Source Profiling | 02_Raw_Data มี Source Inventory และผล profiling ของ UCI, Eurostat และ ONS ทั้ง 3 รูปแบบ |
| 3 Extract → Staging | 03_Warehouse_Results/cs443_dw.db มี stg_uci_sales, stg_eurostat และ stg_ons พร้อม source_system |
| 4 Transform & DQ | Evidence/dq_log.csv ครบ 10 กฎ 4 มิติ และ err_sales.csv มีแถวกัก 17,827 แถว |
| 5 Dimensional Design | รายงานบท 3 อธิบาย Kimball 4 ขั้น Grain, Surrogate Key และ Unknown มี dim_date ใน 7 มิติ และมี Data Dictionary |
| 6 SCD | dim_customer.csv และ Evidence/scd_examples.csv แสดง valid_from, valid_to, is_current และตัวอย่างหลายเวอร์ชัน |
| 7 Load & Reconciliation | Evidence/schema.sql และ checks.csv แสดง DDL กระทบยอดแถว ยอดเงิน และคีย์อ้างอิง |
| 8 Mart & Aggregate | SQLite มี mart_sales และ agg_sales_month_country_product_group รายงานบท 4 เปรียบเทียบ 1,021,350 แถวใน mart กับ 1,042 แถวใน aggregate ตามขอบเขตของแต่ละชุด |
| 9 OLAP | 04_Run_All/project/sql/olap_queries.sql และ 03_Warehouse_Results/OLAP มี SQL และ CSV 8 ข้อ รายงานบท 4 ตีความผล |
| 10 Dashboard & Insight | 05_Dashboard/dashboard.html มี KPI กราฟ 8 กราฟ ตัวกรองประเทศและเดือน บท 5 สรุปข้อเสนอแนะ |
| ส่วนท้าทาย | Galaxy Schema มี fact_sales_line และ fact_market_monthly เชื่อมผ่านมิติประเทศและเดือน |

Fact หลักมี 1,027,021 แถว ครอบคลุมวันที่ 1 ธันวาคม 2009 ถึง 9 ธันวาคม 2011 ไฟล์ต้นทางทั้งห้ามี SHA-256 ตรงกับผล profiling ที่บันทึกไว้
