# Online Retail II · โครงงาน CS443

[อ่านรายการที่ต้องทำก่อนส่งและวิธีแตกฐานข้อมูล](SUBMISSION_STATUS.md)

| ข้อ | โฟลเดอร์ | ใช้เปิดอะไร |
| --- | --- | --- |
| 1 | [01_Report](01_Report/) | รายงาน PDF เดิมและ Markdown ล่าสุด ยังต้องทำ Word และปรับ PDF ให้ตรงกัน มีเนื้อหา ครบ 5 บท บรรณานุกรม ภาคผนวก และแผนภาพ Galaxy Schema |
| 2 | [02_Raw_Data](02_Raw_Data/) | ไฟล์ดิบ XLSX, JSON-stat และ CSV ทั้งห้าไฟล์ พร้อม README, URL, วันที่, License, checksum และผล profiling |
| 3 | [03_Warehouse_Results](03_Warehouse_Results/) | แตก cs443_dw.db.zip เพื่อใช้ SQLite, CSV 2 Fact + 7 Dimension, CSV ผล OLAP Q1–Q8, DDL, DQ Log, Quarantine, SCD และ Reconciliation |
| 4 | [04_Run_All](04_Run_All/) | Python/SQL และคำสั่ง `python run_all.py` สำหรับรันตั้งแต่ Raw Data ถึง Dashboard |
| 5 | [05_Dashboard](05_Dashboard/) | เปิด `dashboard.html` แบบออฟไลน์และดูภาพประกอบใน `Figures/` |
| 6 | [06_AI_Usage_Log](06_AI_Usage_Log/) | AI Usage Log ฉบับรวมในรายงานและสำเนาแยก พร้อมบันทึกการตรวจของสมาชิกที่มี |
| 7 | 07_Presentation_Video (ยังขาด) | แนบคลิป 5–10 นาทีหรือลิงก์ที่เปิดได้ |

[ตารางตรวจตามโจทย์ 10 ขั้น](CHECK_AGAINST_BRIEF.md)

ชื่อโฟลเดอร์ใช้ชื่อหัวข้อเป็นชื่อชั่วคราว ข้อมูลสมาชิก บันทึกการตรวจของสมาชิกบางส่วน และวิดีโอของกลุ่มเป็นรายการรอยืนยันก่อนส่งจริง
