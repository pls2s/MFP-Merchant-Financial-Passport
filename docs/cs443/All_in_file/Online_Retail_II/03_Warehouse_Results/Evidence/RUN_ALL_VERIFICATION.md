# การทดสอบ Run All

วันที่ 14 ธ.ค. 2026 ใช้ Python 3.11 รัน `python run_all.py --output /private/tmp/cs443-dec14-rebuilt` จากโค้ดที่แนบ โดยอ่าน XLSX, JSON-stat และ CSV ใน `02_Raw_Data/sources` ตรวจ checksum ของไฟล์ดิบทั้งห้าและไฟล์กำกับแหล่งข้อมูลผ่านตามรายการ SHA-256

- SHA-256 ของ CSV ตรงกับชุดส่งงานเดิมทั้ง 18 ไฟล์ ได้แก่ 2 Fact, 7 Dimension, Q1–Q8 และ `checks.csv`
- แตก `cs443_dw.db.zip` แล้วตรวจ SHA-256 ของ `cs443_dw.db` ตรงกับฐานเดิมและ [checksum ที่แนบ](../SHA256SUMS.txt) ผล `PRAGMA quick_check` เป็น `ok` ทั้งฐานที่แตกและฐานที่สร้างจาก Run All
- ฐานที่สร้างใหม่มี staging UCI 1,044,848 แถว Eurostat 475 แถว และ ONS 706 แถว ทุกแถวมี `source_system` กระทบยอด Fact ขายได้ 1,027,021 แถวกับแถวกัก 17,827 แถว Fact ตลาดมี 300 แถว ผลตรวจคีย์อ้างอิงเป็นศูนย์และยอดสุทธิตรงกัน £18,855,160.13
- เปิด DDL ใน SQLite ฐานว่างผ่านและเรียก View `mart_sales` ได้
- ทดสอบ Dashboard ที่แนบใน Chrome แบบออฟไลน์ พบ 8 กราฟและตัวกรองประเทศ ช่วงเดือน เดือนข้อมูลไม่เต็ม ช่วงเดือนกลับด้าน และปุ่มล้างตัวกรองทำงาน หน้าจอ 390 พิกเซลไม่มีแถบเลื่อนแนวนอน

## SHA-256 ของ CSV ที่ตรงกัน

| ไฟล์ | SHA-256 |
| --- | --- |
| `dim_country.csv` | `92d9662d7b7fd0c1787522081cb9d82ec52c56efc31dfebcfcc48670b14f615a` |
| `dim_customer.csv` | `72fab208e74b38b892ae6c75157f94e55533bae41cf7997dacab7a0ea0ee0933` |
| `dim_date.csv` | `948d45a383f54bbd64b8b66bf6885208cd7fd96e06ab31abde4f80fb3e742dc6` |
| `dim_market_indicator.csv` | `375e18d6d7037b5d198992e64246b24edfd04ee79dbc0ae91095726f7935cc3c` |
| `dim_month.csv` | `42e64a3cb59fb00eff4efa04d53ebec795200806dda7b17dc975bb85eeacd099` |
| `dim_product.csv` | `6314043bfafd9a977546c919d106847506458120add5526bfe488c0d1e8e1bba` |
| `dim_time_of_day.csv` | `a477635464376abbd120a92ad32879b7ae33a1fa4221b7fa9a9ed24951262041` |
| `fact_market_monthly.csv` | `647eee2186f0491216eb9c7ac4e65b22e5aad9e3e5f020724ef2f74037670299` |
| `fact_sales_line.csv` | `cf6d3e34aa3cb6d6f734c3fa27e55c04ace502265fbaa5ad2a80a5fe96aad6c0` |
| `Q1.csv` | `3cef4323a200481a9113c356df6435af72448a4175791e0d19291ff5616ecc16` |
| `Q2.csv` | `91a926623c18fe838beb2a527d6dacc33573e0c3c52de000beb3786a28c0e015` |
| `Q3.csv` | `31a094f99ab05a55fbbbebe0a5d29b07236a3f7700816a7828418db7c2c50f73` |
| `Q4.csv` | `ba6ac080ab54abfccde4df082f9d277405c2f991bac9f0b0e05ab583a385d4fa` |
| `Q5.csv` | `61aa3f15756b22029472e99ba01228850e119d1675e5e38503e9a31cbd9830ef` |
| `Q6.csv` | `ffd478bcb278ba6b040600fd21b294da80791a1022030a8de3eddf6c639ab4da` |
| `Q7.csv` | `0bfe0b6ff4d5fcc9e9742b2dc98433bb5b95087b89cab53dfb9472d8591f7aca` |
| `Q8.csv` | `b889014571b054678dce9227ca9155a071158dd755dd759179c847c514aa1816` |
| `checks.csv` | `02c18edf4da8dff21a7ba3fcb14c4dcce44405358d2173b0ed4583a9caf65681` |
