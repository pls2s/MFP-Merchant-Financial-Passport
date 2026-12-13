# ฐานข้อมูลและผลการรัน

ดาวน์โหลดจาก GitHub แล้วแตก cs443_dw.db.zip ใน 03_Warehouse_Results ก่อนเปิดฐานข้อมูล

| รายการ | เนื้อหา |
| --- | --- |
| `cs443_dw.db` | SQLite รวม staging, clean, fact, dimension, mart และ aggregate |
| `Fact_Dimension/` | CSV ของ 2 fact และ 7 dimension ทุกตาราง |
| `OLAP/` | CSV ของคำถาม Q1–Q8 ตรงกับหมายเลขในรายงานและสคริปต์ SQL |
| `Evidence/dq_log.csv` | จำนวนแถวตามกฎ DQ วิธีจัดการ และเหตุผล |
| `Evidence/err_sales.csv` | แถวกักพร้อมที่มาและรหัสกฎที่เกี่ยวข้อง |
| `Evidence/checks.csv` | ผลกระทบยอดและตรวจคีย์สำหรับทั้งสอง fact |
| `Evidence/scd_examples.csv` | ลูกค้าที่มีประวัติประเทศหลายเวอร์ชัน |
| `Evidence/schema.sql` | โครงสร้างตาราง ดัชนี และ View ที่ส่งออกจาก SQLite |
| `Evidence/agg_sales_month_country_product_group.csv` | สรุประดับเดือน ประเทศ และกลุ่มสินค้า |
| `Evidence/product_review.csv`, `stock_code_audit.csv` | ผลตรวจการจัดกลุ่มรหัสสินค้า |
