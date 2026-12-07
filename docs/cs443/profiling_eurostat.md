# Profiling: eurostat

สร้างจากไฟล์จริงด้วย `python scripts/cs443_profile_sources.py eurostat` เมื่อ 2026-12-07

## ไฟล์

| ไฟล์ | ไบต์ | SHA-256 |
| --- | --- | --- |
| ei_bsco_m.json | 6,822 | 21e6bd7c179fccd89212b946242107ccfcccd8be0dcccd76ce2606a05690a0da |
| prc_hicp_midx.json | 7,648 | 25cb0b58875a65b4e7c50112492bbcbbca10ca6b945cc02376fd0982b49034bf |

## ที่มา

| ไฟล์ | วันที่ดาวน์โหลด | URL |
| --- | --- | --- |
| ei_bsco_m.json | 2026-12-07 | https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ei_bsco_m?indic=BS-CSMCI&s_adj=SA&geo=UK&geo=IE&geo=DE&geo=FR&geo=NL&geo=ES&geo=BE&geo=PT&geo=SE&geo=IT&sinceTimePeriod=2009-12&untilTimePeriod=2011-12&lang=EN |
| prc_hicp_midx.json | 2026-12-07 | https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_midx?unit=I15&coicop=CP00&geo=UK&geo=IE&geo=DE&geo=FR&geo=NL&geo=ES&geo=BE&geo=PT&geo=SE&geo=IT&sinceTimePeriod=2009-12&untilTimePeriod=2011-12&lang=EN |

## ผล profiling

| ไฟล์ | series | ประเทศ | แถว | ค่าว่าง | เดือนซ้ำ | ช่วงเดือน | ต่ำสุด | สูงสุด | flag | Eurostat อัปเดต |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ei_bsco_m.json | BS-CSMCI | BE | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | -12.1 | -4.0 | ไม่มี | 2026-11-27 |
| ei_bsco_m.json | BS-CSMCI | DE | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | -11.4 | 1.2 | ไม่มี | 2026-11-27 |
| ei_bsco_m.json | BS-CSMCI | ES | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | -16.9 | -7.0 | ไม่มี | 2026-11-27 |
| ei_bsco_m.json | BS-CSMCI | FR | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | -19.8 | -8.3 | ไม่มี | 2026-11-27 |
| ei_bsco_m.json | BS-CSMCI | IE | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | -36.1 | -17.2 | ไม่มี | 2026-11-27 |
| ei_bsco_m.json | BS-CSMCI | IT | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | -25.9 | -9.8 | ไม่มี | 2026-11-27 |
| ei_bsco_m.json | BS-CSMCI | NL | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | -24.3 | 0.6 | ไม่มี | 2026-11-27 |
| ei_bsco_m.json | BS-CSMCI | PT | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | -44.6 | -17.6 | ไม่มี | 2026-11-27 |
| ei_bsco_m.json | BS-CSMCI | SE | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | -4.7 | 7.7 | ไม่มี | 2026-11-27 |
| prc_hicp_midx.json | CP00 | BE | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 89.2 | 96.53 | ไม่มี | 2026-02-06 |
| prc_hicp_midx.json | CP00 | DE | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 91.7 | 96.1 | ไม่มี | 2026-02-06 |
| prc_hicp_midx.json | CP00 | ES | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 91.61 | 98.11 | ไม่มี | 2026-02-06 |
| prc_hicp_midx.json | CP00 | FR | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 92.79 | 97.41 | ไม่มี | 2026-02-06 |
| prc_hicp_midx.json | CP00 | IE | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 95.8 | 97.8 | ไม่มี | 2026-02-06 |
| prc_hicp_midx.json | CP00 | IT | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 90.6 | 97.4 | ไม่มี | 2026-02-06 |
| prc_hicp_midx.json | CP00 | NL | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 90.3 | 95.22 | ไม่มี | 2026-02-06 |
| prc_hicp_midx.json | CP00 | PT | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 91.5 | 97.71 | ไม่มี | 2026-02-06 |
| prc_hicp_midx.json | CP00 | SE | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 95.53 | 98.18 | ไม่มี | 2026-02-06 |
| prc_hicp_midx.json | CP00 | UK | 25 | 0 | 0 | 2009-12 ถึง 2011-12 | 87.8 | 95.1 | ไม่มี | 2026-02-06 |
