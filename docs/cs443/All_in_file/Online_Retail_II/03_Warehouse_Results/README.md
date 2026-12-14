# ฐานข้อมูลและผลการรัน

| รายการ | เนื้อหา |
| --- | --- |
| `cs443_dw.db.zip` | แตกเป็น `cs443_dw.db` ซึ่งเป็น SQLite รวม staging, clean, fact, dimension, mart และ aggregate |
| `Fact_Dimension/` | CSV ของ 2 fact และ 7 dimension ทุกตาราง |
| `OLAP/` | CSV ของคำถาม Q1–Q8 ตรงกับหมายเลขในรายงานและสคริปต์ SQL |
| `Evidence/dq_log.csv` | จำนวนแถวตามกฎ DQ วิธีจัดการ และเหตุผล |
| `Evidence/err_sales.csv` | แถวกักพร้อมที่มาและรหัสกฎที่เกี่ยวข้อง |
| `Evidence/checks.csv` | ผลกระทบยอดและตรวจคีย์สำหรับทั้งสอง fact |
| `Evidence/scd_examples.csv` | ลูกค้าที่มีประวัติประเทศหลายเวอร์ชัน |
| `Evidence/schema.sql` | โครงสร้างตาราง ดัชนี และ View ที่ส่งออกจาก SQLite |
| `Evidence/agg_sales_month_country_product_group.csv` | สรุประดับเดือน ประเทศ และกลุ่มสินค้า |
| `Evidence/product_review.csv`, `stock_code_audit.csv` | ผลตรวจการจัดกลุ่มรหัสสินค้า |

## เปิดและตรวจฐานข้อมูล

แตก `cs443_dw.db.zip` ในโฟลเดอร์ `03_Warehouse_Results` แล้วเปิดไฟล์ `cs443_dw.db` ด้วย SQLite หากตรวจจากเทอร์มินัลให้รันจากโฟลเดอร์เดียวกัน

```bash
unzip cs443_dw.db.zip
shasum -a 256 -c SHA256SUMS.txt
sqlite3 -readonly cs443_dw.db 'PRAGMA quick_check;'
```

ผลที่คาดไว้คือ `cs443_dw.db: OK` และ `ok`

SHA-256 ของไฟล์ฐานที่แตกแล้วคือ `85508a9ec2d89004709d9121c0f04da9ee683232f4c5682d04b6dbdcc23f41bf`
