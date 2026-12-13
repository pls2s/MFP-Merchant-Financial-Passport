import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
import pandas as pd


MONTH_MAP = {
    "JAN": "01", "FEB": "02", "MAR": "03", "APR": "04",
    "MAY": "05", "JUN": "06", "JUL": "07", "AUG": "08",
    "SEP": "09", "OCT": "10", "NOV": "11", "DEC": "12",
}


def load_config(config_path: str = "config/dq_rules_config.json") -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def extract_stage_uci(excel_path: str, conn: sqlite3.Connection) -> pd.DataFrame:
    print("[1/4] กำลังอ่านไฟล์ UCI Online Retail II...")
    dtypes = {
        "Invoice": str,
        "StockCode": str,
        "Description": str,
        "Country": str,
    }
    sheets = ["Year 2009-2010", "Year 2010-2011"]
    frames = []

    for sheet in sheets:
        df = pd.read_excel(excel_path, sheet_name=sheet, dtype=dtypes)
        df["source_system"] = "uci_online_retail_ii"
        df["source_file"] = Path(excel_path).name
        df["source_sheet"] = sheet
        # แถวที่ 1 ใน Excel คือ header ดังนั้นข้อมูลแถวแรกคือแถวที่ 2
        df["source_row"] = df.index + 2
        frames.append(df)

    raw_total = sum(len(f) for f in frames)
    print(f"   - แถวรวม 2 ชีตก่อนตัดช่วงซ้ำ: {raw_total:,} แถว")

    # ตัดช่วงซ้ำ 2010-12-01 ถึง 2010-12-09 ออกจากชีต Year 2009-2010 (เก็บของชีต Year 2010-2011)
    df_0910 = frames[0].copy()
    dt_0910 = pd.to_datetime(df_0910["InvoiceDate"])
    overlap_mask = (dt_0910 >= "2010-12-01") & (dt_0910 < "2010-12-10")
    overlap = frames[1][frames[1]["InvoiceDate"] < "2010-12-10"]
    cols = list(df_0910.columns[:8])
    def fingerprints(frame):
        return sorted(pd.util.hash_pandas_object(frame[cols].astype("string"), index=False))
    if fingerprints(df_0910[overlap_mask]) != fingerprints(overlap):
        raise ValueError("UCI overlap differs across sheets")
    df_0910_clean = df_0910[~overlap_mask]

    df_all = pd.concat([df_0910_clean, frames[1]], ignore_index=True)

    # แปลงชื่อคอลัมน์เป็น snake_case และจัดการชนิดข้อมูล
    df_stg = pd.DataFrame({
        "invoice": df_all["Invoice"].str.strip(),
        "stock_code": df_all["StockCode"].str.strip(),
        "description": df_all["Description"],
        "quantity": pd.to_numeric(df_all["Quantity"], errors="coerce").astype("Int64"),
        "invoice_date": pd.to_datetime(df_all["InvoiceDate"]).dt.strftime("%Y-%m-%d %H:%M:%S"),
        "price": pd.to_numeric(df_all["Price"], errors="coerce"),
        "customer_id": pd.to_numeric(df_all["Customer ID"], errors="coerce").astype("Int64"),
        "country": df_all["Country"].str.strip(),
        "source_system": df_all["source_system"],
        "source_file": df_all["source_file"],
        "source_sheet": df_all["source_sheet"],
        "source_row": df_all["source_row"],
    })

    print(f"   - แถวหลังตัดช่วงซ้ำ (stg_uci_sales): {len(df_stg):,} แถว (เป้าหมาย: 1,044,848)")
    assert len(df_stg) == 1_044_848, f"จำนวนแถวไม่ตรง! ได้ {len(df_stg)}"

    df_stg.to_sql("stg_uci_sales", conn, if_exists="replace", index=False)
    return df_stg


def parse_jsonstat(json_path: str, dataset_name: str, source_system: str) -> pd.DataFrame:
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    dim_ids = data["id"]
    dim_sizes = data["size"]
    dimensions = data["dimension"]
    values = data["value"]

    # สร้าง list ของ (code, label) ตามลำดับ index ของแต่ละมิติ
    dim_categories = []
    for d_id in dim_ids:
        cat_index = dimensions[d_id]["category"]["index"]
        if isinstance(cat_index, dict):
            ordered = sorted(cat_index.items(), key=lambda x: x[1])
            dim_categories.append([k for k, _ in ordered])
        else:
            dim_categories.append(list(cat_index))

    rows = []
    total_cells = 1
    for s in dim_sizes:
        total_cells *= s

    for flat_idx in range(total_cells):
        val = values.get(str(flat_idx)) if isinstance(values, dict) else (
            values[flat_idx] if flat_idx < len(values) else None
        )
        if val is None:
            continue

        # แปลง flat index เป็นพิกัดของแต่ละมิติ
        coords = {}
        rem = flat_idx
        for d_id, size, cats in zip(reversed(dim_ids), reversed(dim_sizes), reversed(dim_categories)):
            coords[d_id] = cats[rem % size]
            rem //= size

        indicator_code = coords.get("coicop") or coords.get("indic") or ""
        rows.append({
            "dataset": dataset_name,
            "indicator_code": indicator_code,
            "unit": coords.get("unit", ""),
            "s_adj": coords.get("s_adj", ""),
            "geo": coords.get("geo", ""),
            "period": coords.get("time", ""),
            "value": float(val),
            "status_flag": None,
            "source_system": source_system,
            "source_file": Path(json_path).name,
        })

    return pd.DataFrame(rows)


def extract_stage_eurostat(cfg: dict, conn: sqlite3.Connection) -> None:
    print("[2/4] กำลังอ่านไฟล์ Eurostat JSON...")
    df_hicp = parse_jsonstat(
        cfg["raw_paths"]["eurostat_hicp"],
        "prc_hicp_midx",
        "eurostat_prc_hicp_midx",
    )
    df_bsco = parse_jsonstat(
        cfg["raw_paths"]["eurostat_bsco"],
        "ei_bsco_m",
        "eurostat_ei_bsco_m",
    )
    df_euro = pd.concat([df_hicp, df_bsco], ignore_index=True)
    print(f"   - โหลด stg_eurostat สำเร็จ: {len(df_euro):,} แถว (HICP={len(df_hicp)}, BSCO={len(df_bsco)})")
    df_euro.to_sql("stg_eurostat", conn, if_exists="replace", index=False)


def parse_ons_csv(csv_path: str, series_id: str, source_system: str) -> pd.DataFrame:
    df_raw = pd.read_csv(csv_path, header=None, names=["raw_period", "raw_value"], dtype=str)
    rows = []
    for _, r in df_raw.iterrows():
        p = str(r["raw_period"]).strip()
        m = re.match(r"^(\d{4})\s+([A-Z]{3})$", p)
        if m and m.group(2) in MONTH_MAP:
            period_ym = f"{m.group(1)}-{MONTH_MAP[m.group(2)]}"
            rows.append({
                "series_id": series_id,
                "period": period_ym,
                "value": float(r["raw_value"]),
                "source_system": source_system,
                "source_file": Path(csv_path).name,
            })
    return pd.DataFrame(rows)


def extract_stage_ons(cfg: dict, conn: sqlite3.Connection) -> None:
    print("[3/4] กำลังอ่านไฟล์ ONS CSV...")
    df_j596 = parse_ons_csv(cfg["raw_paths"]["ons_j596"], "J596", "ons_j596")
    df_j4mc = parse_ons_csv(cfg["raw_paths"]["ons_j4mc"], "J4MC", "ons_j4mc")
    df_ons = pd.concat([df_j596, df_j4mc], ignore_index=True)
    print(f"   - โหลด stg_ons สำเร็จ: {len(df_ons):,} แถว (J596={len(df_j596)}, J4MC={len(df_j4mc)})")
    df_ons.to_sql("stg_ons", conn, if_exists="replace", index=False)


def run_dq_and_quarantine(df_uci: pd.DataFrame, cfg: dict, conn: sqlite3.Connection) -> None:
    print("[4/4] กำลังรันกฎตรวจสอบ Data Quality และสร้าง Quarantine...")
    policies = cfg["d06_policies"]
    run_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # นิยามเงื่อนไขกฎ DQ ทั้ง 10 ข้อ (4 มิติ)
    business_cols = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]
    rules = [
        ("DQ-01", "Uniqueness", "Exact duplicate rows (ทุกคอลัมน์ธุรกิจซ้ำกัน)",
         df_uci.duplicated(subset=business_cols, keep="first"), policies["DQ-01_exact_duplicates"]),
        ("DQ-02", "Completeness", "Customer ID เป็นค่าว่าง",
         df_uci["customer_id"].isna(), policies["DQ-02_null_customer_id"]),
        ("DQ-03", "Completeness", "Description เป็นค่าว่าง",
         df_uci["description"].isna() | (df_uci["description"].str.strip() == ""), policies["DQ-03_null_description"]),
        ("DQ-04", "Validity", "Price เท่ากับ 0",
         df_uci["price"] == 0, policies["DQ-04_zero_price"]),
        ("DQ-05", "Validity", "Price ติดลบ (< 0)",
         df_uci["price"] < 0, policies["DQ-05_negative_price"]),
        ("DQ-06", "Validity", "StockCode ไม่ขึ้นต้นด้วยตัวเลข 5 หลัก",
         ~df_uci["stock_code"].fillna("").str.match(r"^\d{5}"), policies["DQ-06_non_5digit_stockcode"]),
        ("DQ-07", "Validity", "Country เป็น Unspecified หรือ European Community",
         df_uci["country"].isin(["Unspecified", "European Community"]), policies["DQ-07_ambiguous_country"]),
        ("DQ-08", "Consistency", "ใบแจ้งหนี้ขึ้นต้นด้วย A (ปรับหนี้สูญ)",
         df_uci["invoice"].fillna("").str.startswith("A"), policies["DQ-08_bad_debt_invoice_a"]),
        ("DQ-09", "Consistency", "Quantity <= 0 ที่ไม่ใช่ใบยกเลิก (C)",
         (df_uci["quantity"] <= 0) & (~df_uci["invoice"].fillna("").str.startswith("C")), policies["DQ-09_non_cancel_qty_le_zero"]),
        ("DQ-10", "Consistency", "ใบยกเลิก (C) แต่ Quantity > 0",
         df_uci["invoice"].fillna("").str.startswith("C") & (df_uci["quantity"] > 0), policies["DQ-10_cancel_qty_gt_zero"]),
    ]

    dq_logs = []
    quarantine_mask = pd.Series(False, index=df_uci.index)
    quarantine_reasons = pd.Series("", index=df_uci.index)
    quarantine_rule_ids = pd.Series("", index=df_uci.index)

    for rule_id, dim, desc, mask, pol in rules:
        count = int(mask.sum())
        action = pol["action"]
        reason = pol["reason"]

        dq_logs.append({
            "run_timestamp": run_ts,
            "rule_id": rule_id,
            "dimension": dim,
            "rule_description": desc,
            "affected_rows": count,
            "action_taken": action,
            "reason": reason,
        })

        if action == "quarantine":
            newly_flagged = mask
            quarantine_mask = quarantine_mask | newly_flagged
            quarantine_rule_ids = quarantine_rule_ids.where(~newly_flagged, quarantine_rule_ids + rule_id + ";")
            quarantine_reasons = quarantine_reasons.where(~newly_flagged, quarantine_reasons + desc + "; ")

    df_dq_log = pd.DataFrame(dq_logs)
    df_dq_log.to_sql("dq_log", conn, if_exists="replace", index_label="log_id")

    df_quarantine = df_uci[quarantine_mask].copy()
    df_quarantine["rule_id"] = quarantine_rule_ids[quarantine_mask].str.rstrip(";")
    df_quarantine["quarantine_reason"] = quarantine_reasons[quarantine_mask].str.rstrip("; ")
    df_quarantine.to_sql("quarantine_uci_sales", conn, if_exists="replace", index=False)

    df_quarantine.to_sql("err_sales", conn, if_exists="replace", index=False)
    conn.execute("CREATE UNIQUE INDEX err_origin ON err_sales(source_sheet,source_row)")
    conn.execute("DROP VIEW IF EXISTS clean_sales")
    conn.execute("""CREATE VIEW clean_sales AS SELECT s.*,
        MIN(invoice_date) OVER (PARTITION BY invoice) AS invoice_date_clean
        FROM stg_uci_sales s WHERE NOT EXISTS (
        SELECT 1 FROM err_sales e WHERE e.source_sheet=s.source_sheet AND e.source_row=s.source_row)""")
    print("\n=== สรุปผล DQ Log ===")
    print(df_dq_log[["rule_id", "dimension", "affected_rows", "action_taken"]].to_string(index=False))
    print(f"\nรวมแถวที่ถูกกักลง quarantine_uci_sales: {len(df_quarantine):,} แถว")
    print(f"คงเหลือแถวพร้อมส่งต่อให้คนที่ 4 ทำ Fact/Dim: {len(df_uci) - len(df_quarantine):,} แถว")


def main():
    cfg = load_config()
    db_path = Path(cfg["database_path"])
    db_path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(db_path) as conn:
        df_uci = extract_stage_uci(cfg["raw_paths"]["uci_excel"], conn)
        extract_stage_eurostat(cfg, conn)
        extract_stage_ons(cfg, conn)
        run_dq_and_quarantine(df_uci, cfg, conn)

    print(f"\nเสร็จสมบูรณ์! บันทึกฐานข้อมูลลง: {db_path}")


if __name__ == "__main__":
    main()
