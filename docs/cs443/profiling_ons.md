# Profiling: ons

สร้างจากไฟล์จริงด้วย `python scripts/cs443_profile_sources.py ons` เมื่อ 2026-12-07

## ไฟล์

| ไฟล์ | ไบต์ | SHA-256 |
| --- | --- | --- |
| j596.csv | 11,831 | 50f5fdb983d4a49b7e35358d05c36a4aa4a406cef6402ee605746316b53fc6f3 |
| j4mc.csv | 6,044 | b8fa028867a6daeeb1623cfc8d35d34ba3346053634e99824a00d3d559479b73 |

| ไฟล์ | วันที่ดาวน์โหลด | URL |
| --- | --- | --- |
| j596.csv | 2026-12-07 | https://www.ons.gov.uk/generator?format=csv&uri=/businessindustryandtrade/retailindustry/timeseries/j596/drsi |
| j4mc.csv | 2026-12-07 | https://www.ons.gov.uk/generator?format=csv&uri=/businessindustryandtrade/retailindustry/timeseries/j4mc/drsi |

## ผล profiling (เฉพาะแถวรายเดือน 2009-12 ถึง 2011-12)

| series | ชื่อ | แถว | ค่าว่าง | เดือนซ้ำ | ช่วงเดือน | ต่ำสุด | สูงสุด | ONS เผยแพร่ |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| J596 | RSI:Value Not seasonally Adjusted:Non-store Retailing:All Business Index | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 20.1 | 36.6 | 20-11-2026 |
| J4MC | Internet sales as a percentage of total retail sales (ratio) (%) | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 6.4 | 10.3 | 20-11-2026 |

ไฟล์ ONS มีส่วนหัวหลายบรรทัด และรวมแถวรายปี รายไตรมาส และรายเดือนไว้ด้วยกัน ต้องเลือกเฉพาะรายเดือนก่อนโหลด
