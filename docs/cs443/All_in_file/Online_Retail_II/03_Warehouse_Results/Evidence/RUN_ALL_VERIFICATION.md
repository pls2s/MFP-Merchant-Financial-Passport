# การทดสอบ Run All

ทดสอบ `python run_all.py` ด้วย Python 3.11 จากโครงสร้างในแพ็กเกจโดยใช้ Raw Data ที่แนบมา Pipeline สร้าง SQLite, CSV และ HTML ใหม่ได้ตั้งแต่ต้น

- ไฟล์ checks.csv และ CSV ผล Q1–Q8 จากการรันซ้ำมี SHA-256 ตรงกับไฟล์แนบทั้ง 9 ไฟล์
- เปิด DDL ใน SQLite ฐานว่างผ่าน และเรียกดู View ได้
- SQLite quick_check ผ่าน ตาราง staging ทั้งสามมี source_system ทุกแถว
- ทดสอบ Dashboard ใน Chrome แบบออฟไลน์ แสดง 8 กราฟและรองรับการกรองประเทศ ช่วงเดือน เดือนข้อมูลไม่เต็ม และปุ่มล้างตัวกรอง
