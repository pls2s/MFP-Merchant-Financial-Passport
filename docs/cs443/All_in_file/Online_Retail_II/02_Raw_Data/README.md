# README ของ raw data — CS443

ในแพ็กเกจนี้เก็บ Raw data ใน `sources/` ส่วน repository ใช้ `data/raw/` ซึ่ง `.gitignore` กันไว้ ตอนทำ ZIP ให้แนบเฉพาะโฟลเดอร์ `online_retail_ii/`, `eurostat/` และ `ons/` พร้อมไฟล์นี้ **ห้ามแนบ `rossmann/`** และห้ามแก้ไฟล์ต้นฉบับหลังดาวน์โหลด

| แหล่ง | ไฟล์ใน `data/raw/` | รูปแบบ | วันที่ดาวน์โหลด | แถว | ช่วงเวลา | License |
| --- | --- | --- | --- | --- | --- | --- |
| [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) | `online_retail_ii/online_retail_II.xlsx` | XLSX (2 ชีต) | 2026-12-07 | 525,461 + 541,910 = 1,067,371 (ไม่นับช่วงซ้ำ 1,044,848) | 2009-12-01 ถึง 2011-12-09 | CC BY 4.0 |
| [Eurostat `ei_bsco_m`](https://ec.europa.eu/eurostat/databrowser/view/ei_bsco_m/default/table) | `eurostat/ei_bsco_m.json` | JSON-stat | 2026-12-07 | 225 (9 ประเทศ) **ไม่โหลดเข้า warehouse** (D-03) | 2009-12 ถึง 2011-12 | ใช้ซ้ำได้เมื่ออ้างที่มา |
| [Eurostat `prc_hicp_midx`](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_midx/default/table) | `eurostat/prc_hicp_midx.json` | JSON-stat | 2026-12-07 | 250 (10 ประเทศ) | 2009-12 ถึง 2011-12 | ใช้ซ้ำได้เมื่ออ้างที่มา |
| [ONS `J596`](https://www.ons.gov.uk/businessindustryandtrade/retailindustry/timeseries/j596/drsi) | `ons/j596.csv` | CSV | 2026-12-07 | ใช้ 25 แถวรายเดือน | ใช้ 2009-12 ถึง 2011-12 | Open Government Licence |
| [ONS `J4MC`](https://www.ons.gov.uk/businessindustryandtrade/retailindustry/timeseries/j4mc/drsi) | `ons/j4mc.csv` | CSV | 2026-12-07 | ใช้ 25 แถวรายเดือน | ใช้ 2009-12 ถึง 2011-12 | Open Government Licence |

"แถว" ของ JSON นับเป็นค่ารายเดือนหลังแปลงเป็นตาราง ไฟล์ ONS มีข้อมูลช่วงอื่นรวมอยู่ด้วย URL ที่ดาวน์โหลดจริงและ SHA-256 อยู่ในรายงาน [UCI](profiling_uci.md), [Eurostat](profiling_eurostat.md) และ [ONS](profiling_ons.md) ไฟล์ `_downloads.json` เป็นบันทึกที่สคริปต์สร้าง ไม่ใช่ข้อมูลจากแหล่ง

## วิธีดาวน์โหลดและตรวจ

รันจาก root ของ repository ไม่ต้องสมัครสมาชิก ต้องมี `pandas` และ `openpyxl` (อยู่ใน `ai/requirements.txt`)

```bash
python scripts/cs443_fetch_sources.py
python scripts/cs443_profile_sources.py uci
python scripts/cs443_profile_sources.py eurostat
python scripts/cs443_profile_sources.py ons
```

Eurostat และ ONS ปรับข้อมูลย้อนหลังได้ ถ้าดาวน์โหลดใหม่แล้ว SHA-256 เปลี่ยน ให้อัปเดตวันที่และแจ้งทีม ETL

## ข้อความอ้างที่มา

- Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D
- Source: Eurostat, `prc_hicp_midx` (และ `ei_bsco_m` ซึ่งดาวน์โหลดไว้แต่ไม่ได้ใช้วิเคราะห์), accessed 2026-12-07
- Source: Office for National Statistics, series J596 และ J4MC (Retail Sales Index), accessed 2026-12-07, licensed under the Open Government Licence

ถ้าคำนวณหรือปรับฐานดัชนี ให้ระบุว่าเป็นการคำนวณของกลุ่ม


ไฟล์ในแพ็กเกจดาวน์โหลดซ้ำวันที่ 14 ธันวาคม 2569 ค่า SHA-256 ของไฟล์ต้นฉบับทั้งห้าตรงกับรายงาน profiling เดิม ดูวันที่และ URL จริงใน `sources/*/_downloads.json`
