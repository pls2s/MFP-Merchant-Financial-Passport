# Run All

เปิด terminal ที่โฟลเดอร์ `04_Run_All` ใช้ Python 3.11 ขึ้นไป

```bash
python -m pip install -r requirements.txt
python run_all.py
```

สคริปต์อ่าน Raw Data จากโฟลเดอร์ข้างเคียงตามโครงสร้างใน ZIP แล้วรัน ETL, DQ, SQLite, Reconciliation, OLAP และสร้างแดชบอร์ด ผลใหม่อยู่ใน `Rebuilt/` ระดับเดียวกับโฟลเดอร์นี้ ใช้ `python run_all.py --output อีกโฟลเดอร์` เพื่อรันซ้ำโดยเก็บผลรอบก่อน
