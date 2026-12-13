# การออกแบบ Data Warehouse, SCD Type 2 และ OLAP (คนที่ 4) — CS443

**ผู้รับผิดชอบ:** คนที่ 4 (Data Warehouse และ OLAP)  
**ผู้ตรวจทาน:** คนที่ 3 และ คนที่ 5  
**อ้างอิงมติกลุ่ม:** `D-01` ถึง `D-10` จาก `BUSINESS_QUESTIONS.md` และ `SOURCE_INVENTORY.md`

---

## 1. สถาปัตยกรรม Galaxy Schema (2 Facts + 7 Dimensions)

ระบบใช้ฐานข้อมูลเชิงสัมพันธ์ **SQLite (`data/warehouse/cs443_dw.db`)** ออกแบบเป็น **Galaxy Schema** ประกอบด้วยตาราง Fact 2 ตารางที่ใช้ Conformed Dimension ร่วมกัน (`dim_month` และ `dim_country`) เพื่อหลีกเลี่ยงการนำค่าดัชนีรายเดือนไปวางซ้ำในแถวรายการขาย

- **Fact 1 (`fact_sales_line`):**
  - **Grain:** 1 แถว = 1 บรรทัดรายการสินค้าในใบแจ้งหนี้ (หลังผ่านกฎทำความสะอาด D-06)
  - **Measures:** `quantity` (บวกได้), `line_amount = quantity × price` (บวกได้), `is_cancellation` (ธง `1` = ใบยกเลิก `C`, `0` = รายการปกติ)
  - **Degenerate Dimension:** `invoice` (เลขที่ใบแจ้งหนี้)
- **Fact 2 (`fact_market_monthly`):**
  - **Grain:** 1 แถว = 1 เดือน × 1 ประเทศ × 1 ตัวชี้วัด (ครอบคลุม 25 เดือน: `2009-12` ถึง `2011-12`)
  - **Measures:** `indicator_value` (ค่าดัชนี/สัดส่วน — ห้ามนำมาบวกข้ามเดือนหรือข้ามตัวชี้วัด)

---

## 2. รายละเอียด Dimension และนโยบาย SCD (D-05, D-08)

ตารางร้านค้าและตัวชี้วัดใช้คีย์ตัวแทน ส่วนวัน เดือน และชั่วโมงใช้คีย์ปฏิทิน และมีแถว **Unknown (`key = -1`)** เพื่อป้องกัน Foreign Key ว่างในตาราง Fact

| ตาราง | Grain | ประเภท SCD | เหตุผลในการเลือก SCD |
| --- | --- | --- | --- |
| `dim_date` | 1 วัน (`2009-12-01` ถึง `2011-12-09`) | Type 0 | ค่าปฏิทินคงที่ไม่เปลี่ยนแปลง เชื่อมกับ `dim_month` ผ่าน `month_key` |
| `dim_month` | 1 เดือน (`200912` ถึง `201112`) | Type 0 | Shrunken rollup dimension สำหรับเชื่อม `fact_sales_line` และ `fact_market_monthly` (Drill-across) |
| `dim_time_of_day` | 1 ชั่วโมง (`0` ถึง `23`) | Type 0 | ช่วงเวลาในวันคงที่ ใช้แบ่งช่วงเช้า/บ่าย/เย็น/นอกเวลา |
| `dim_product` | 1 รหัสสินค้า (`stock_code`) | Type 1 | ใช้ชื่อที่พบบ่อยที่สุดเป็นชื่อหลัก (หากเสมอกันใช้ชื่อล่าสุด) และจัดกลุ่มตาม `ref_stock_code_group` |
| `dim_customer` | ลูกค้า × ช่วงเวลาของประเทศ | **Type 2** | เก็บประวัติการเปลี่ยนประเทศของลูกค้า 13 ราย (`valid_from`, `valid_to`, `is_current`) เพื่อให้ยอดขายในอดีตผูกกับประเทศ ณ เวลานั้น |
| `dim_country` | 1 ประเทศ | Type 1 | เชื่อมชื่อประเทศใน UCI กับรหัส `eurostat_geo` (เช่น `EIRE` → `IE`) |
| `dim_market_indicator` | 1 ซีรีส์ตัวชี้วัด | Type 1 | เก็บคำอธิบายซีรีส์ของ Eurostat (`CP00`) และ ONS (`J596`, `J4MC`) |

> **ข้อควรระวังในการคำนวณ KPI ลูกค้า:** ตาราง `dim_customer` เป็น SCD Type 2 ทำให้ลูกค้า 1 รายมีได้หลาย `customer_key` การนับจำนวนลูกค้าต้องใช้ `COUNT(DISTINCT customer_id)` (Natural Key) และไม่นับแถว Unknown (`customer_id IS NOT NULL`)

---

## 3. Data Dictionary ฉบับย่อ

### 3.1 `fact_sales_line`
| คอลัมน์ | ชนิด | Key | คำอธิบาย |
| --- | --- | --- | --- |
| `sales_line_key` | INTEGER | PK | Surrogate key ประจำแถวรายการขาย |
| `invoice` | TEXT | DD | เลขที่ใบแจ้งหนี้ (Degenerate Dimension) |
| `date_key` | INTEGER | FK | เชื่อม `dim_date.date_key` (`YYYYMMDD`) |
| `time_key` | INTEGER | FK | เชื่อม `dim_time_of_day.time_key` (`0`–`23`) |
| `product_key` | INTEGER | FK | เชื่อม `dim_product.product_key` |
| `customer_key` | INTEGER | FK | เชื่อม `dim_customer.customer_key` (เวอร์ชันตามวันที่ออกบิล) |
| `country_key` | INTEGER | FK | เชื่อม `dim_country.country_key` |
| `quantity` | INTEGER | Measure | จำนวนชิ้น (ติดลบสำหรับใบยกเลิก `C`) |
| `unit_price` | REAL | Attr | ราคาต่อหน่วย (ปอนด์สเตอร์ลิง) |
| `line_amount` | REAL | Measure | มูลค่ารวมของบรรทัด (`quantity × unit_price`) |
| `is_cancellation` | INTEGER | Flag | `1` = ใบยกเลิกขึ้นต้นด้วย `C`, `0` = รายการปกติ |

### 3.2 `fact_market_monthly`
| คอลัมน์ | ชนิด | Key | คำอธิบาย |
| --- | --- | --- | --- |
| `market_monthly_key` | INTEGER | PK | Surrogate key ประจำแถวตัวชี้วัดรายเดือน |
| `month_key` | INTEGER | FK | เชื่อม `dim_month.month_key` (`YYYYMM`) |
| `country_key` | INTEGER | FK | เชื่อม `dim_country.country_key` |
| `indicator_key` | INTEGER | FK | เชื่อม `dim_market_indicator.indicator_key` |
| `indicator_value` | REAL | Measure | ค่าดัชนี HICP (2015=100), ดัชนี J596 หรือสัดส่วน J4MC (%) |

---

## 4. Data Mart, Aggregate และ OLAP Queries (`sql/olap_queries.sql`)

- **`mart_sales` (View):** เชื่อม `fact_sales_line` กับ Dimension ทั้ง 5 ตาราง โดยกรองเฉพาะ `product_group = 'สินค้า'` เพื่อตัดค่าส่ง ค่าธรรมเนียม รายการทดสอบ และใบปรับหนี้สูญ (`A`) ออกจากยอดขายของร้าน
- **`agg_sales_month_country_product_group` (Table):** ตารางสรุประดับ `month_key × country_key × product_group` เก็บ `gross_sales`, `cancel_amount`, `net_sales`, `net_quantity`, `line_count` เพื่อเร่งความเร็วให้ Dashboard
- **OLAP Queries 8 ข้อ (`sql/olap_queries.sql`):**
  1. **Q1 (Roll-up):** สรุปยอดขายขั้นต้น ยอดยกเลิก ยอดขายสุทธิ คำสั่งซื้อ และยอดต่อคำสั่งซื้อ ระดับวัน → เดือน → ไตรมาส → ปี
  2. **Q2 (Window Function — Ranking & Cumulative %):** จัดอันดับสินค้าขายดีและสัดส่วนยอดขายสะสม (Pareto)
  3. **Q3 (Window Function — Cohort / Retention):** นับลูกค้าใหม่รายเดือนและสัดส่วนยอดขายจากลูกค้าเดิม (เริ่ม `2010-01`)
  4. **Q4 (Drill-down):** วิเคราะห์ยอดขายต่างประเทศเจาะลึกระดับภาพรวม → รายประเทศ → ม.ค.–พ.ย. ของปี 2010 และ 2011 พร้อมจำนวนลูกค้า
  5. **Q5 (Pivot):** เปรียบเทียบคำสั่งซื้อเฉลี่ยต่อวันที่มีรายการ แยกตามวันในสัปดาห์ × ช่วงเวลาของวัน
  6. **Q6 (Dice):** วิเคราะห์ยอดและอัตรายกเลิกตามเงื่อนไขเฉพาะกลุ่มประเทศ × รหัสสินค้า × ช่วงเดือน
  7. **Q7 (Slice + Drill-across + Window `LAG`):** เทียบอัตราเติบโต YoY ของยอดขายลูกค้า UK กับดัชนีตลาด ONS `J596` และ `J4MC`
  8. **Q8 (Slice + Drill-across + Window `LAG`):** ปรับยอดขายลูกค้า UK ด้วยดัชนีเงินเฟ้อ Eurostat HICP (`CP00`) เพื่อหาการเติบโตที่แท้จริง
