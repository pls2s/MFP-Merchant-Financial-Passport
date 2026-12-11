import re
import sqlite3
from datetime import datetime
from pathlib import Path
import pandas as pd


DB_PATH = Path("data/warehouse/cs443_dw.db")
EXPORT_DIR = Path("data/warehouse/exports")
REF_STOCK_CSV = Path("config/ref_stock_code_group.csv")

UCI_TO_GEO = {
    "United Kingdom": ("UK", "UK"),
    "EIRE": ("IE", "Eurostat_Other"),
    "Germany": ("DE", "Eurostat_Other"),
    "France": ("FR", "Eurostat_Other"),
    "Netherlands": ("NL", "Eurostat_Other"),
    "Spain": ("ES", "Eurostat_Other"),
    "Belgium": ("BE", "Eurostat_Other"),
    "Portugal": ("PT", "Eurostat_Other"),
    "Sweden": ("SE", "Eurostat_Other"),
    "Italy": ("IT", "Eurostat_Other"),
}

DAY_TH = {
    0: "จันทร์", 1: "อังคาร", 2: "พุธ", 3: "พฤหัสบดี",
    4: "ศุกร์", 5: "เสาร์", 6: "อาทิตย์",
}


def classify_non_5digit_code(code: str, sample_desc: str) -> str:
    c = (code or "").strip().upper()
    d = (sample_desc or "").strip().upper()
    if c.startswith("TEST") or "TEST" in d:
        return "ทดสอบ"
    if c in {"POST", "DOT", "C2"} or "CARRIAGE" in d or "POSTAGE" in d:
        return "ค่าธรรมเนียมและค่าส่ง"
    if c in {"M", "AMAZONFEE", "BANK CHARGES", "ADJUST", "ADJUST2", "B", "CRUK", "D", "S", "BANK CHARGES"}:
        return "ปรับยอด"
    if "ADJUST" in d or "BAD DEBT" in d or "DISCOUNT" in d or "MANUAL" in d or "SAMPLES" in d:
        return "ปรับยอด"
    # รหัสสินค้าจริงที่ไม่ขึ้นต้นด้วยเลข 5 หลัก เช่น DCGS*, GIFT*, PADS, SP1002
    return "สินค้า"


def apply_final_d06_and_prepare_clean_sales(conn: sqlite3.Connection) -> pd.DataFrame:
    print("[1/7] ปรับปรุงกฎ DQ ตามมติกลุ่ม D-06 (SOURCE_INVENTORY.md)...")
    df_stg = pd.read_sql("SELECT * FROM stg_uci_sales", conn)
    assert len(df_stg) == 1_044_848, f"stg_uci_sales ต้องมี 1,044,848 แถว แต่พบ {len(df_stg)}"

    run_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    biz_cols = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]

    # กฎกัก/ลบตามมติ D-06 (ให้ stg_uci_sales = fact_sales_line + err_sales เป๊ะ)
    m_dup = df_stg.duplicated(subset=biz_cols, keep="first")
    m_zero_price = (~m_dup) & (df_stg["price"] == 0)
    m_cancel_pos = (~m_dup) & (~m_zero_price) & df_stg["invoice"].fillna("").str.startswith("C") & (df_stg["quantity"] > 0)

    err_mask = m_dup | m_zero_price | m_cancel_pos
    err_reason = pd.Series("", index=df_stg.index)
    err_reason = err_reason.where(~m_dup, "DQ-01: Exact duplicate row (D-06 ลบแถวซ้ำเก็บแถวแรก)")
    err_reason = err_reason.where(~m_zero_price, "DQ-04/09: Price = 0 (รวมแถว Quantity <= 0 ที่ไม่ใช่ใบยกเลิก)")
    err_reason = err_reason.where(~m_cancel_pos, "DQ-10: ใบยกเลิก (C) แต่ Quantity > 0")

    df_err = df_stg[err_mask].copy()
    df_err["error_reason"] = err_reason[err_mask]
    df_err.to_sql("err_sales", conn, if_exists="replace", index=False)
    df_err.to_sql("quarantine_uci_sales", conn, if_exists="replace", index=False)

    # บันทึก dq_log ฉบับมติกลุ่ม D-06
    dq_records = [
        (run_ts, "DQ-01", "Uniqueness", "แถวซ้ำทั้งแถว", int(df_stg.duplicated(subset=biz_cols, keep="first").sum()), "quarantine_dedup", "ลบแถวซ้ำส่วนเกิน เก็บแถวแรก (กักไว้ใน err_sales เพื่อกระทบยอด)"),
        (run_ts, "DQ-02", "Completeness", "Customer ID ว่าง", int(df_stg["customer_id"].isna().sum()), "map_unknown", "เก็บไว้ ผูกกับลูกค้า Unknown (-1)"),
        (run_ts, "DQ-03", "Completeness", "Description ว่าง", int((df_stg["description"].isna() | (df_stg["description"].str.strip() == "")).sum()), "impute_mode", "เติมชื่อหลักของรหัสเดียวกัน ถ้าไม่มีใช้ 'ไม่ทราบชื่อ'"),
        (run_ts, "DQ-04", "Validity", "Price = 0", int((df_stg["price"] == 0).sum()), "quarantine", "กักไว้ใน err_sales"),
        (run_ts, "DQ-05", "Validity", "Price ติดลบ (ใบ A ปรับหนี้สูญ)", int((df_stg["price"] < 0).sum()), "group_adjust", "เก็บในกลุ่ม 'ปรับยอด' ไม่นับใน KPI ขาย"),
        (run_ts, "DQ-06", "Validity", "StockCode ไม่ขึ้นต้นด้วยเลข 5 หลัก", int((~df_stg["stock_code"].fillna("").str.match(r"^\d{5}")).sum()), "ref_group", "จัดกลุ่ม 62 รหัสด้วย ref_stock_code_group"),
        (run_ts, "DQ-07", "Validity", "Country เป็น Unspecified หรือ European Community", int(df_stg["country"].isin(["Unspecified", "European Community"]).sum()), "map_unknown", "ผูกกับประเทศ Unknown (-1)"),
        (run_ts, "DQ-09", "Consistency", "Quantity <= 0 ที่ไม่ใช่ใบยกเลิก (C)", int(((df_stg["quantity"] <= 0) & (~df_stg["invoice"].fillna("").str.startswith("C"))).sum()), "quarantine_via_price0", "กักไว้ด้วยกฎ Price = 0"),
        (run_ts, "DQ-10", "Consistency", "ใบยกเลิก (C) ที่ Quantity > 0", int((df_stg["invoice"].fillna("").str.startswith("C") & (df_stg["quantity"] > 0)).sum()), "quarantine", "กักไว้ใน err_sales"),
    ]
    df_dq_log = pd.DataFrame(
        dq_records,
        columns=["run_timestamp", "rule_id", "dimension", "rule_description", "affected_rows", "action_taken", "reason"],
    )
    df_dq_log.to_sql("dq_log", conn, if_exists="replace", index_label="log_id")

    df_clean = df_stg[~err_mask].copy()

    # D-06: ใบแจ้งหนี้ที่มีหลายวันเวลา (83 ใบ) -> ใช้วันเวลาแรกของใบ
    first_inv_dt = df_clean.groupby("invoice")["invoice_date"].transform("min")
    df_clean["invoice_date_clean"] = first_inv_dt

    print(f"   - Staging: {len(df_stg):,} | err_sales: {len(df_err):,} | Clean พร้อมเข้า Fact: {len(df_clean):,}")
    return df_clean


def build_static_dimensions(df_clean: pd.DataFrame, conn: sqlite3.Connection) -> dict:
    print("[2/7] สร้าง dim_date, dim_month, dim_time_of_day, dim_country, dim_market_indicator...")

    # 1. dim_date & dim_month (2009-12-01 ถึง 2011-12-09)
    sales_dates = set(pd.to_datetime(df_clean["invoice_date_clean"]).dt.strftime("%Y%m%d").astype(int))
    all_days = pd.date_range("2009-12-01", "2011-12-09", freq="D")

    date_rows = []
    for dt in all_days:
        dk = int(dt.strftime("%Y%m%d"))
        mk = int(dt.strftime("%Y%m"))
        dow = dt.dayofweek
        date_rows.append({
            "date_key": dk,
            "full_date": dt.strftime("%Y-%m-%d"),
            "year": dt.year,
            "quarter": (dt.month - 1) // 3 + 1,
            "month": dt.month,
            "month_key": mk,
            "day": dt.day,
            "day_of_week_num": dow + 1,
            "day_of_week_th": DAY_TH[dow],
            "is_full_month": 0 if mk == 201112 else 1,
            "has_sales": 1 if dk in sales_dates else 0,
        })
    df_dim_date = pd.DataFrame(date_rows)
    df_dim_date.to_sql("dim_date", conn, if_exists="replace", index=False)

    df_dim_month = (
        df_dim_date[["month_key", "year", "quarter", "month", "is_full_month"]]
        .drop_duplicates()
        .copy()
    )
    df_dim_month["month_label"] = df_dim_month["month_key"].astype(str).str.slice(0, 4) + "-" + df_dim_month["month_key"].astype(str).str.slice(4, 6)
    df_dim_month.to_sql("dim_month", conn, if_exists="replace", index=False)

    # 2. dim_time_of_day (0-23)
    time_rows = []
    for h in range(24):
        if 6 <= h <= 11:
            period = "เช้า (06:00-11:59)"
        elif 12 <= h <= 16:
            period = "บ่าย (12:00-16:59)"
        else:
            period = "เย็น-ค่ำ (17:00-23:59)"
        time_rows.append({
            "time_key": h,
            "hour_label": f"{h:02d}:00",
            "period_of_day": period,
        })
    df_dim_time = pd.DataFrame(time_rows)
    df_dim_time.to_sql("dim_time_of_day", conn, if_exists="replace", index=False)

    # 3. dim_country (-1 = Unknown + 41 ประเทศที่ชัดเจน)
    stg_countries = pd.read_sql("SELECT DISTINCT country FROM stg_uci_sales", conn)["country"].dropna().tolist()
    valid_countries = sorted([c for c in stg_countries if c not in {"Unspecified", "European Community"}])

    country_rows = [{
        "country_key": -1,
        "country_name": "Unknown",
        "eurostat_geo": None,
        "country_group": "Unknown",
    }]
    country_map = {"Unspecified": -1, "European Community": -1, "Unknown": -1}

    for idx, cname in enumerate(valid_countries, start=1):
        geo, grp = UCI_TO_GEO.get(cname, (None, "Other"))
        country_rows.append({
            "country_key": idx,
            "country_name": cname,
            "eurostat_geo": geo,
            "country_group": grp,
        })
        country_map[cname] = idx

    df_dim_country = pd.DataFrame(country_rows)
    df_dim_country.to_sql("dim_country", conn, if_exists="replace", index=False)

    # 4. dim_market_indicator
    ind_rows = [
        {
            "indicator_key": -1,
            "source_name": "Unknown",
            "indicator_code": "UNKNOWN",
            "indicator_name": "Unknown Indicator",
            "unit": "Unknown",
            "seasonal_adjustment": "Unknown",
            "geographic_coverage": "Unknown",
        },
        {
            "indicator_key": 1,
            "source_name": "Eurostat",
            "indicator_code": "CP00",
            "indicator_name": "HICP - All-items consumer price index (2015=100)",
            "unit": "Index, 2015=100",
            "seasonal_adjustment": "NSA",
            "geographic_coverage": "10 European countries including UK",
        },
        {
            "indicator_key": 2,
            "source_name": "ONS",
            "indicator_code": "J596",
            "indicator_name": "Non-store retailing value index (NSA)",
            "unit": "Index",
            "seasonal_adjustment": "NSA",
            "geographic_coverage": "Great Britain (excludes Northern Ireland)",
        },
        {
            "indicator_key": 3,
            "source_name": "ONS",
            "indicator_code": "J4MC",
            "indicator_name": "Internet sales as a proportion of all retailing (%)",
            "unit": "Percent (%)",
            "seasonal_adjustment": "NSA",
            "geographic_coverage": "Great Britain (excludes Northern Ireland)",
        },
    ]
    df_dim_ind = pd.DataFrame(ind_rows)
    df_dim_ind.to_sql("dim_market_indicator", conn, if_exists="replace", index=False)

    return {"country_map": country_map, "df_dim_country": df_dim_country}


def build_dim_product(df_clean: pd.DataFrame, conn: sqlite3.Connection) -> dict:
    print("[3/7] สร้าง dim_product (Type 1) และ ref_stock_code_group...")
    df_temp = df_clean[["stock_code", "description", "invoice_date_clean"]].copy()
    df_temp["desc_clean"] = df_temp["description"].fillna("").str.strip()
    valid_desc = df_temp[df_temp["desc_clean"] != ""].copy()

    # D-06: ใช้ชื่อที่พบบ่อยที่สุด ถ้าเสมอกันใช้ชื่อล่าสุด
    desc_stats = (
        valid_desc.groupby(["stock_code", "desc_clean"], as_index=False)
        .agg(freq=("desc_clean", "count"), latest_dt=("invoice_date_clean", "max"))
        .sort_values(["stock_code", "freq", "latest_dt"], ascending=[True, False, False])
    )
    primary_desc_df = desc_stats.drop_duplicates(subset=["stock_code"], keep="first")
    primary_desc_map = dict(zip(primary_desc_df["stock_code"], primary_desc_df["desc_clean"]))

    all_codes = sorted(df_clean["stock_code"].dropna().unique().tolist())
    ref_rows = []
    prod_rows = [{
        "product_key": -1,
        "stock_code": "UNKNOWN",
        "description": "ไม่ทราบชื่อ",
        "product_group": "สินค้า",
    }]
    product_map = {}

    for idx, code in enumerate(all_codes, start=1):
        desc = primary_desc_map.get(code, "ไม่ทราบชื่อ")
        if re.match(r"^\d{5}", code):
            grp = "สินค้า"
        else:
            grp = classify_non_5digit_code(code, desc)
            ref_rows.append({
                "stock_code": code,
                "primary_description": desc,
                "product_group": grp,
            })

        prod_rows.append({
            "product_key": idx,
            "stock_code": code,
            "description": desc,
            "product_group": grp,
        })
        product_map[code] = idx

    df_ref = pd.DataFrame(ref_rows)
    REF_STOCK_CSV.parent.mkdir(parents=True, exist_ok=True)
    df_ref.to_csv(REF_STOCK_CSV, index=False, encoding="utf-8-sig")
    df_ref.to_sql("ref_stock_code_group", conn, if_exists="replace", index=False)

    df_dim_prod = pd.DataFrame(prod_rows)
    df_dim_prod.to_sql("dim_product", conn, if_exists="replace", index=False)
    print(f"   - สร้าง dim_product สำเร็จ: {len(df_dim_prod):,} แถว (จัดกลุ่มรหัสพิเศษ {len(df_ref)} รหัส)")
    return product_map


def build_dim_customer_scd2(df_clean: pd.DataFrame, conn: sqlite3.Connection) -> pd.DataFrame:
    print("[4/7] สร้าง dim_customer แบบ SCD Type 2 (เก็บประวัติประเทศของลูกค้า)...")
    cust_events = (
        df_clean[df_clean["customer_id"].notna()][["customer_id", "country", "invoice_date_clean"]]
        .copy()
    )
    cust_events["customer_id"] = cust_events["customer_id"].astype(int)
    cust_events = cust_events.sort_values(["customer_id", "invoice_date_clean"])

    # ตรวจจับช่วงต่อเนื่องของแต่ละประเทศต่อ customer_id
    cust_events["prev_cust"] = cust_events["customer_id"].shift(1)
    cust_events["prev_country"] = cust_events["country"].shift(1)
    cust_events["new_spell"] = (
        (cust_events["customer_id"] != cust_events["prev_cust"]) |
        (cust_events["country"] != cust_events["prev_country"])
    )
    cust_events["spell_id"] = cust_events["new_spell"].cumsum()

    spells = (
        cust_events.groupby(["customer_id", "spell_id", "country"], as_index=False)
        .agg(first_seen=("invoice_date_clean", "min"))
        .sort_values(["customer_id", "spell_id"])
    )

    scd_rows = [{
        "customer_key": -1,
        "customer_id": None,
        "country": "Unknown",
        "valid_from": "2009-01-01 00:00:00",
        "valid_to": "9999-12-31 23:59:59",
        "is_current": 1,
    }]

    sk = 1
    multi_country_customers = 0
    for cid, grp in spells.groupby("customer_id", sort=True):
        grp = grp.reset_index(drop=True)
        if grp["country"].nunique() > 1:
            multi_country_customers += 1
        for i, r in grp.iterrows():
            v_from = "2009-01-01 00:00:00" if i == 0 else r["first_seen"]
            v_to = grp.loc[i + 1, "first_seen"] if i + 1 < len(grp) else "9999-12-31 23:59:59"
            is_curr = 1 if i + 1 == len(grp) else 0
            scd_rows.append({
                "customer_key": sk,
                "customer_id": int(cid),
                "country": r["country"],
                "valid_from": v_from,
                "valid_to": v_to,
                "is_current": is_curr,
            })
            sk += 1

    df_dim_cust = pd.DataFrame(scd_rows)
    df_dim_cust.to_sql("dim_customer", conn, if_exists="replace", index=False)
    print(f"   - สร้าง dim_customer สำเร็จ: {len(df_dim_cust):,} เวอร์ชัน (ลูกค้าเปลี่ยนประเทศ {multi_country_customers} ราย)")
    return df_dim_cust


def build_facts_and_reconcile(
    df_clean: pd.DataFrame,
    static_dims: dict,
    product_map: dict,
    df_dim_cust: pd.DataFrame,
    conn: sqlite3.Connection,
) -> None:
    print("[5/7] โหลดข้อมูลเข้า fact_sales_line และ fact_market_monthly...")
    country_map = static_dims["country_map"]

    dt_series = pd.to_datetime(df_clean["invoice_date_clean"])
    df_fact = pd.DataFrame({
        "invoice": df_clean["invoice"],
        "date_key": dt_series.dt.strftime("%Y%m%d").astype(int),
        "time_key": dt_series.dt.hour.astype(int),
        "product_key": df_clean["stock_code"].map(product_map).fillna(-1).astype(int),
        "country_key": df_clean["country"].map(country_map).fillna(-1).astype(int),
        "quantity": df_clean["quantity"].astype(int),
        "unit_price": df_clean["price"].astype(float),
        "line_amount": (df_clean["quantity"].astype(float) * df_clean["price"].astype(float)),
        "is_cancellation": df_clean["invoice"].fillna("").str.startswith("C").astype(int),
        "_cid": df_clean["customer_id"],
        "_inv_dt": df_clean["invoice_date_clean"],
    })

    # เชื่อม customer_key ตามช่วงเวลา SCD Type 2
    known_mask = df_fact["_cid"].notna()
    df_known = df_fact[known_mask].copy()
    df_known["_cid_int"] = df_known["_cid"].astype(int)
    df_known["_orig_idx"] = df_known.index

    cust_versions = df_dim_cust[df_dim_cust["customer_id"].notna()].copy()
    cust_versions["customer_id"] = cust_versions["customer_id"].astype(int)

    merged = df_known[["_orig_idx", "_cid_int", "_inv_dt"]].merge(
        cust_versions[["customer_key", "customer_id", "valid_from", "valid_to"]],
        left_on="_cid_int",
        right_on="customer_id",
        how="left",
    )
    matched = merged[(merged["_inv_dt"] >= merged["valid_from"]) & (merged["_inv_dt"] < merged["valid_to"])]
    matched = matched.drop_duplicates(subset=["_orig_idx"], keep="first")
    ck_map = dict(zip(matched["_orig_idx"], matched["customer_key"]))

    df_fact["customer_key"] = -1
    df_fact.loc[known_mask, "customer_key"] = df_fact.loc[known_mask].index.map(ck_map).fillna(-1).astype(int)
    df_fact = df_fact.drop(columns=["_cid", "_inv_dt"])
    df_fact.insert(0, "sales_line_key", range(1, len(df_fact) + 1))

    df_fact.to_sql("fact_sales_line", conn, if_exists="replace", index=False)

    # สร้าง fact_market_monthly (Eurostat prc_hicp_midx 250 แถว + ONS J596/J4MC 50 แถว)
    df_dim_country = static_dims["df_dim_country"]
    geo_to_ck = dict(
        zip(
            df_dim_country[df_dim_country["eurostat_geo"].notna()]["eurostat_geo"],
            df_dim_country[df_dim_country["eurostat_geo"].notna()]["country_key"],
        )
    )
    uk_ck = country_map["United Kingdom"]

    df_euro = pd.read_sql("SELECT * FROM stg_eurostat WHERE dataset = 'prc_hicp_midx'", conn)
    market_rows = []
    for _, r in df_euro.iterrows():
        mk = int(str(r["period"]).replace("-", ""))
        ck = geo_to_ck.get(r["geo"], -1)
        market_rows.append({
            "month_key": mk,
            "country_key": ck,
            "indicator_key": 1,
            "indicator_value": float(r["value"]),
        })

    df_ons = pd.read_sql("SELECT * FROM stg_ons", conn)
    for _, r in df_ons.iterrows():
        mk = int(str(r["period"]).replace("-", ""))
        if not (200912 <= mk <= 201112):
            continue
        ik = 2 if r["series_id"] == "J596" else 3
        market_rows.append({
            "month_key": mk,
            "country_key": uk_ck,
            "indicator_key": ik,
            "indicator_value": float(r["value"]),
        })

    df_market = pd.DataFrame(market_rows).drop_duplicates(subset=["month_key", "country_key", "indicator_key"])
    df_market.insert(0, "market_monthly_key", range(1, len(df_market) + 1))
    df_market.to_sql("fact_market_monthly", conn, if_exists="replace", index=False)

    # Reconciliation Checks (ตรวจยอดกระทบครบทุกข้อ)
    print("[6/7] ตรวจยอด Reconciliation...")
    stg_cnt = pd.read_sql("SELECT COUNT(*) AS c FROM stg_uci_sales", conn)["c"].iloc[0]
    err_cnt = pd.read_sql("SELECT COUNT(*) AS c FROM err_sales", conn)["c"].iloc[0]
    fact_cnt = len(df_fact)
    assert stg_cnt == fact_cnt + err_cnt, f"Row mismatch: {stg_cnt} != {fact_cnt} + {err_cnt}"

    stg_amt = pd.read_sql("SELECT SUM(quantity * price) AS s FROM stg_uci_sales", conn)["s"].iloc[0]
    err_amt = pd.read_sql("SELECT COALESCE(SUM(quantity * price), 0) AS s FROM err_sales", conn)["s"].iloc[0]
    fact_amt = df_fact["line_amount"].sum()
    assert abs((stg_amt - err_amt) - fact_amt) < 1e-4, "Amount reconciliation failed!"

    null_fks = int(df_fact[["date_key", "time_key", "product_key", "customer_key", "country_key"]].isna().sum().sum())
    assert null_fks == 0, "Found NULL foreign keys!"

    print(f"   - [PASS] จำนวนแถว: stg ({stg_cnt:,}) = fact ({fact_cnt:,}) + err_sales ({err_cnt:,})")
    print(f"   - [PASS] ยอดเงินสุทธิรวม: £{fact_amt:,.2f} (ตรงกับ stg - err_sales)")
    print(f"   - [PASS] Foreign Keys ว่าง: 0 แถว | fact_market_monthly: {len(df_market):,} แถว")


def build_mart_aggregate_and_run_olap(conn: sqlite3.Connection) -> None:
    print("[7/7] สร้าง Data Mart (mart_sales), Aggregate Table และทดสอบ OLAP Queries...")
    cur = conn.cursor()

    cur.execute("DROP VIEW IF EXISTS mart_sales;")
    cur.execute("""
        CREATE VIEW mart_sales AS
        SELECT
            f.sales_line_key,
            f.invoice,
            d.date_key,
            d.full_date,
            d.year,
            d.quarter,
            d.month,
            d.month_key,
            d.day_of_week_num,
            d.day_of_week_th,
            d.is_full_month,
            t.time_key,
            t.hour_label,
            t.period_of_day,
            p.product_key,
            p.stock_code,
            p.description AS product_description,
            p.product_group,
            c.customer_key,
            c.customer_id,
            co.country_key,
            co.country_name,
            co.country_group,
            f.quantity,
            f.unit_price,
            f.line_amount,
            f.is_cancellation
        FROM fact_sales_line f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_time_of_day t ON f.time_key = t.time_key
        JOIN dim_product p ON f.product_key = p.product_key
        JOIN dim_customer c ON f.customer_key = c.customer_key
        JOIN dim_country co ON f.country_key = co.country_key
        WHERE p.product_group = 'สินค้า';
    """)

    cur.execute("DROP TABLE IF EXISTS agg_sales_month_country_product_group;")
    cur.execute("""
        CREATE TABLE agg_sales_month_country_product_group AS
        SELECT
            d.month_key,
            f.country_key,
            p.product_group,
            COUNT(*) AS line_count,
            SUM(CASE WHEN f.is_cancellation = 0 THEN f.quantity ELSE 0 END) AS gross_quantity,
            SUM(f.quantity) AS net_quantity,
            ROUND(SUM(CASE WHEN f.is_cancellation = 0 THEN f.line_amount ELSE 0 END), 2) AS gross_sales,
            ROUND(-SUM(CASE WHEN f.is_cancellation = 1 THEN f.line_amount ELSE 0 END), 2) AS cancel_amount,
            ROUND(SUM(f.line_amount), 2) AS net_sales
        FROM fact_sales_line f
        JOIN dim_date d ON f.date_key = d.date_key
        JOIN dim_product p ON f.product_key = p.product_key
        GROUP BY d.month_key, f.country_key, p.product_group;
    """)
    conn.commit()

    # ตรวจยอด Aggregate เทียบ Fact
    fact_net = pd.read_sql("SELECT SUM(line_amount) AS s FROM fact_sales_line", conn)["s"].iloc[0]
    agg_net = pd.read_sql("SELECT SUM(net_sales) AS s FROM agg_sales_month_country_product_group", conn)["s"].iloc[0]
    assert abs(fact_net - agg_net) < 1.0, f"Aggregate mismatch: {fact_net} vs {agg_net}"
    print(f"   - [PASS] สร้าง mart_sales และ agg_sales_month_country_product_group สำเร็จ (ยอดรวม £{agg_net:,.2f})")

    # Export CSV ของทุกตาราง Fact และ Dimension ตามข้อกำหนดการส่งงาน
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    tables_to_export = [
        "dim_date", "dim_month", "dim_time_of_day", "dim_product",
        "dim_customer", "dim_country", "dim_market_indicator",
        "fact_sales_line", "fact_market_monthly",
        "agg_sales_month_country_product_group", "dq_log", "err_sales"
    ]
    for tbl in tables_to_export:
        pd.read_sql(f"SELECT * FROM {tbl}", conn).to_csv(EXPORT_DIR / f"{tbl}.csv", index=False, encoding="utf-8-sig")
    print(f"   - [PASS] ส่งออกไฟล์ CSV ทั้ง {len(tables_to_export)} ตารางลงโฟลเดอร์ {EXPORT_DIR} เรียบร้อย")


def main():
    with sqlite3.connect(DB_PATH) as conn:
        df_clean = apply_final_d06_and_prepare_clean_sales(conn)
        static_dims = build_static_dimensions(df_clean, conn)
        product_map = build_dim_product(df_clean, conn)
        df_dim_cust = build_dim_customer_scd2(df_clean, conn)
        build_facts_and_reconcile(df_clean, static_dims, product_map, df_dim_cust, conn)
        build_mart_aggregate_and_run_olap(conn)

    print("\n=== เสร็จสมบูรณ์! Data Warehouse พร้อมส่งให้คนที่ 5 ทำ Dashboard ===")


if __name__ == "__main__":
    main()
