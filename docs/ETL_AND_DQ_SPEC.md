# ข้อกำหนดการทำ ETL และ Data Quality (คนที่ 3) — CS443

**ผู้รับผิดชอบ:** คนที่ 3 (ETL และ Data Quality)  
**ผู้ตรวจทาน:** คนที่ 2 และ คนที่ 4  
**สถานะ:** ร่างโครงสร้าง Staging, DQ Log, Quarantine และกฎตรวจสอบ (รอลงมติวิธีจัดการรายข้อใน D-06)

---

## 1. ภาพรวม Pipeline (ส่วนของคนที่ 3)

```text
data/raw/ (สคริปต์คนที่ 2)
   ├── online_retail_ii/online_retail_II.xlsx  ──► stg_uci_sales ──► ตรวจ DQ ──► quarantine_uci_sales
   ├── eurostat/*.json                         ──► stg_eurostat                    └── dq_log
   └── ons/*.csv                               ──► stg_ons
```

- **ฐานข้อมูลกลาง:** SQLite ไฟล์เดียว (`data/warehouse/cs443_dw.db`) ตามข้อเสนอ D-09
- **หลักการ:** ไม่แก้ไขไฟล์ใน `data/raw/` โดยตรง ทุกแถวใน Staging ต้องมีคอลัมน์อ้างอิงกลับไปยังไฟล์ต้นฉบับได้เสมอ

---

## 2. โครงสร้างตาราง Staging (`stg_*`)

### 2.1 `stg_uci_sales`
- **เงื่อนไขการโหลด:** อ่าน `Invoice`, `StockCode`, `Description`, `Country` เป็นข้อความ (`str`), แปลง `Customer ID` เป็นจำนวนเต็ม (คงค่าว่างไว้), และตัดช่วงวันที่ซ้ำ `2010-12-01` ถึง `2010-12-09` ออกจากชีต `Year 2009-2010` (คงชุดของชีต `Year 2010-2011` ไว้)
- **จุดกระทบยอดตั้งต้น:** หลังตัดช่วงซ้ำต้องได้ **1,044,848 แถว** (53,628 ใบแจ้งหนี้)

| คอลัมน์ | ชนิดข้อมูล | คำอธิบาย |
| --- | --- | --- |
| `invoice` | TEXT | เลขที่ใบแจ้งหนี้ (คงตัวอักษรนำหน้าเช่น `C`, `A`) |
| `stock_code` | TEXT | รหัสสินค้า |
| `description` | TEXT | ชื่อ/รายละเอียดสินค้า |
| `quantity` | INTEGER | จำนวนชิ้น |
| `invoice_date` | TEXT | วันเวลาที่ออกรายการตามไฟล์ต้นฉบับ |
| `price` | REAL | ราคาต่อหน่วย (ปอนด์) |
| `customer_id` | INTEGER | รหัสลูกค้า (NULL ถ้าไม่มี) |
| `country` | TEXT | ชื่อประเทศตามไฟล์ต้นฉบับ |
| `source_system` | TEXT | ค่าคงที่ `'uci_online_retail_ii'` |
| `source_file` | TEXT | ชื่อไฟล์ต้นทาง (`online_retail_II.xlsx`) |
| `source_sheet` | TEXT | ชื่อชีต (`Year 2009-2010` หรือ `Year 2010-2011`) |
| `source_row` | INTEGER | ลำดับแถวในชีต Excel (เริ่มนับแถวข้อมูลแรกที่ 2) |

### 2.2 `stg_eurostat`
- **จุดกระทบยอดตั้งต้น:** `prc_hicp_midx` = 250 แถว (10 ประเทศ × 25 เดือน), `ei_bsco_m` = 225 แถว (9 ประเทศ × 25 เดือน — รอมติ D-03 ว่าจะโหลดเข้า Fact หรือไม่)

| คอลัมน์ | ชนิดข้อมูล | คำอธิบาย |
| --- | --- | --- |
| `dataset` | TEXT | `prc_hicp_midx` หรือ `ei_bsco_m` |
| `indicator_code` | TEXT | `CP00` หรือ `BS-CSMCI` |
| `unit` | TEXT | หน่วยวัดตามไฟล์ JSON |
| `s_adj` | TEXT | การปรับฤดูกาล (`NSA` ฯลฯ) |
| `geo` | TEXT | รหัสประเทศ Eurostat (`UK`, `DE`, `FR` ฯลฯ) |
| `period` | TEXT | เดือนรูปแบบ `YYYY-MM` |
| `value` | REAL | ค่าดัชนี |
| `status_flag` | TEXT | สถานะข้อมูล (ถ้ามี) |
| `source_system` | TEXT | `'eurostat_prc_hicp_midx'` หรือ `'eurostat_ei_bsco_m'` |
| `source_file` | TEXT | ชื่อไฟล์ต้นทาง |

### 2.3 `stg_ons`
- **จุดกระทบยอดตั้งต้น:** ซีรีส์ `J596` และ `J4MC` ซีรีส์ละ 25 เดือน (รวม 50 แถว)

| คอลัมน์ | ชนิดข้อมูล | คำอธิบาย |
| --- | --- | --- |
| `series_id` | TEXT | `J596` หรือ `J4MC` |
| `period` | TEXT | เดือนรูปแบบ `YYYY-MM` (แปลงจาก `2010 JAN`) |
| `value` | REAL | ค่าดัชนีหรือสัดส่วน (%) |
| `source_system` | TEXT | `'ons_j596'` หรือ `'ons_j4mc'` |
| `source_file` | TEXT | ชื่อไฟล์ต้นทาง (`j596.csv` หรือ `j4mc.csv`) |

---

## 3. โครงสร้างตาราง `dq_log` และ `quarantine_uci_sales`

### 3.1 `dq_log` (บันทึกผลการตรวจทุกกฎ)
| คอลัมน์ | ชนิดข้อมูล | คำอธิบาย |
| --- | --- | --- |
| `log_id` | INTEGER PK | ลำดับรายการ |
| `run_timestamp` | TEXT | วันเวลาที่รัน Pipeline |
| `rule_id` | TEXT | รหัสกฎ (`DQ-01` ถึง `DQ-10`) |
| `dimension` | TEXT | มิติคุณภาพข้อมูล (`Uniqueness`, `Completeness`, `Validity`, `Consistency`) |
| `rule_description` | TEXT | คำอธิบายเงื่อนไขที่ตรวจ |
| `affected_rows` | INTEGER | จำนวนแถวที่ตรวจพบ |
| `action_taken` | TEXT | วิธีจัดการตาม Config (`quarantine`, `flag_only`, `map_unknown` ฯลฯ) |
| `reason` | TEXT | เหตุผลทางธุรกิจ/เทคนิค |

### 3.2 `quarantine_uci_sales` (เก็บแถวที่ถูกกักกัน)
- เก็บคอลัมน์ทั้งหมดเหมือน `stg_uci_sales` เพิ่มเติมด้วย `rule_id` (รหัสกฎที่ตก) และ `quarantine_reason` (สาเหตุที่กัก) เพื่อให้ย้อนตรวจสอบและกระทบยอด `stg_uci_sales = fact_sales_line + quarantine_uci_sales` ได้ครบ 100%

---

## 4. ร่างกฎตรวจสอบคุณภาพข้อมูล (DQ Rules — 10 กฎ / 4 มิติ)

อ้างอิงมิติคุณภาพจาก `SOURCE_INVENTORY.md` และรายการปัญหาจาก `BUSINESS_QUESTIONS.md` ข้อ 6:

| Rule ID | มิติคุณภาพ (Dimension) | รายการตรวจสอบ | จำนวนที่พบ (อ้างอิง Profiling) | แนวทางจัดการเบื้องต้น (ตั้งค่าใน `config/dq_rules_config.json`) |
| --- | --- | --- | --- | --- |
| `DQ-01` | **Uniqueness** | แถวซ้ำกันทุกคอลัมน์ (Exact duplicate rows) | 11,812 แถว | รอมติ D-06 (กักแถวซ้ำส่วนเกิน หรือเก็บไว้) |
| `DQ-02` | **Completeness** | ไม่มีรหัสลูกค้า (`customer_id IS NULL`) | 235,287 แถว | เก็บไว้ใน Fact และผูกกับลูกค้า Unknown (`key = -1`) |
| `DQ-03` | **Completeness** | ไม่มีรายละเอียดสินค้า (`description IS NULL`) | 4,275 แถว | เติมชื่อหลักจาก `stock_code` เดียวกัน หรือใช้ Unknown |
| `DQ-04` | **Validity** | ราคาเท่ากับศูนย์ (`price = 0`) | 6,024 แถว | กักลง Quarantine (ไม่นับเป็นแถวขาย) |
| `DQ-05` | **Validity** | ราคาติดลบ (`price < 0`) | 5 แถว | กักลง Quarantine (ไม่นับเป็นแถวขาย) |
| `DQ-06` | **Validity** | `stock_code` ไม่ขึ้นต้นด้วยเลข 5 หลัก | 5,992 แถว (62 รหัส) | ใช้ตารางอ้างอิงจัดกลุ่ม 4 ประเภท (ทำร่วมกับคนที่ 1) |
| `DQ-07` | **Validity** | ประเทศเป็น `Unspecified` หรือ `European Community` | 817 แถว | เก็บไว้ใน Fact และผูกกับประเทศ Unknown (`key = -1`) |
| `DQ-08` | **Consistency** | ใบแจ้งหนี้ขึ้นต้น `A` (ปรับหนี้สูญ, StockCode `B`) | 6 แถว | กักลง Quarantine (ไม่นับในยอดขาย) |
| `DQ-09` | **Consistency** | `quantity <= 0` ที่ไม่ใช่ใบยกเลิก (`invoice` ไม่ขึ้นต้น `C`) | 3,393 แถว | กักลง Quarantine (ไม่นับเป็นแถวขาย) |
| `DQ-10` | **Consistency** | ใบยกเลิก (`C`) ที่ `quantity > 0` | 1 แถว | กักลง Quarantine เพื่อตรวจสอบเฉพาะรายการ |

> **หมายเหตุเพิ่มเติม:** กรณีใบแจ้งหนี้ที่มีวันเวลามากกว่า 1 ค่า (83 ใบ) จะจัดการในขั้นตอน Transform ตามมติ D-06 (เลือกวันเวลาแรกของใบ หรือคงตามบรรทัด) และ**ห้ามลบแถวใบยกเลิก (`C`) ปกติ** เพราะต้องใช้คำนวณยอดขายสุทธิและตอบคำถาม Q6
