"""Profile the raw CS443 sources as downloaded, before any cleaning.

Run from the repository root: python scripts/cs443_profile_sources.py <source>
Sources: uci, eurostat, ons.
Each run writes docs/cs443/profiling_<source>.md.

Every figure in the reports is computed from the files in data/raw/. If a file is
missing the script stops and writes nothing.
"""

import hashlib
import json
import sys
from datetime import date
from itertools import product
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "docs" / "cs443"


def table(headers: list[str], rows: list[tuple]) -> str:
    def cell(value) -> str:
        return f"{value:,}" if isinstance(value, int) else str(value).replace("|", "\\|")

    lines = ["| " + " | ".join(headers) + " |", "|" + " --- |" * len(headers)]
    return "\n".join(lines + ["| " + " | ".join(map(cell, row)) + " |" for row in rows])


def file_rows(paths: list[Path]) -> list[tuple]:
    return [(p.name, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()) for p in paths]


def download_table(raw_dir: Path) -> str:
    downloads = json.loads((raw_dir / "_downloads.json").read_text(encoding="utf-8"))
    return table(["ไฟล์", "วันที่ดาวน์โหลด", "URL"], [(n, d["downloaded"], d["url"]) for n, d in downloads.items()])


def eurostat_frame(data: dict) -> pd.DataFrame:
    """Flatten JSON-stat: one row per possible cell, with missing cells kept as NaN."""
    codes = [sorted(data["dimension"][d]["category"]["index"].items(), key=lambda kv: kv[1]) for d in data["id"]]
    frame = pd.DataFrame(product(*[[code for code, _ in dim] for dim in codes]), columns=data["id"])
    frame["value"] = [data["value"].get(str(i)) for i in range(len(frame))]
    frame["flag"] = [data.get("status", {}).get(str(i), "") for i in range(len(frame))]
    return frame


def profile_eurostat(raw_dir: Path) -> str:
    downloads = json.loads((raw_dir / "_downloads.json").read_text(encoding="utf-8"))
    paths = [raw_dir / name for name in downloads]
    rows = []
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        series_dim = "coicop" if "coicop" in data["id"] else "indic"
        for (code, geo), part in eurostat_frame(data).groupby([series_dim, "geo"]):
            rows.append((
                path.name, code, geo, len(part), int(part["value"].isna().sum()), int(part.duplicated("time").sum()),
                f"{part['time'].min()} ถึง {part['time'].max()}", part["value"].min(), part["value"].max(),
                ", ".join(sorted(set(part["flag"]) - {""})) or "ไม่มี", data["updated"][:10],
            ))
    return "\n\n".join([
        "## ไฟล์", table(["ไฟล์", "ไบต์", "SHA-256"], file_rows(paths)),
        "## ที่มา", download_table(raw_dir),
        "## ผล profiling",
        table(["ไฟล์", "series", "ประเทศ", "แถว", "ค่าว่าง", "เดือนซ้ำ", "ช่วงเดือน", "ต่ำสุด", "สูงสุด", "flag", "Eurostat อัปเดต"], rows),
    ])


UCI_COLUMNS = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"]
# UCI country name -> Eurostat geo code, for the countries downloaded by cs443_fetch_sources.py
UCI_TO_GEO = {
    "United Kingdom": "UK", "EIRE": "IE", "Germany": "DE", "France": "FR", "Netherlands": "NL",
    "Spain": "ES", "Belgium": "BE", "Portugal": "PT", "Sweden": "SE", "Italy": "IT",
}


def drop_sheet_overlap(first: pd.DataFrame, second: pd.DataFrame) -> tuple[pd.DataFrame, int, bool]:
    """Join the two yearly sheets, keeping the second sheet's copy of the days both cover.

    Returns the joined rows, how many rows were dropped from the first sheet, and
    whether both copies of the shared period were identical.
    """
    start, end = second["InvoiceDate"].min(), first["InvoiceDate"].max()
    ours, theirs = first[first["InvoiceDate"] >= start], second[second["InvoiceDate"] <= end]
    key = lambda frame: frame.sort_values(UCI_COLUMNS).reset_index(drop=True)[UCI_COLUMNS]
    joined = pd.concat([first[first["InvoiceDate"] < start], second], ignore_index=True)
    return joined, len(ours), key(ours).equals(key(theirs))


def uci_checks(data: pd.DataFrame) -> dict[str, int]:
    cancelled = data["Invoice"].str.startswith("C")
    quantity, price = data["Quantity"], data["Price"]
    sold = data[(quantity > 0) & (price > 0)]
    checks = {
        "แถวซ้ำทั้งแถว": data.duplicated(UCI_COLUMNS).sum(),
        "Customer ID ว่าง": data["Customer ID"].isna().sum(),
        "Description ว่าง": data["Description"].isna().sum(),
        "ใบยกเลิก (Invoice ขึ้นต้นด้วย C)": cancelled.sum(),
        "ใบยกเลิกที่ Quantity > 0": (cancelled & (quantity > 0)).sum(),
        "Invoice ขึ้นต้นด้วยตัวอักษรอื่นที่ไม่ใช่ C": (~cancelled & ~data["Invoice"].str[0].str.isdigit()).sum(),
        "Quantity ≤ 0 แต่ไม่ใช่ใบยกเลิก": ((quantity <= 0) & ~cancelled).sum(),
        "Price = 0": (price == 0).sum(),
        "Price ติดลบ": (price < 0).sum(),
        "StockCode ไม่ขึ้นต้นด้วยเลข 5 หลัก": (~data["StockCode"].str.match(r"\d{5}")).sum(),
        "Country เป็น Unspecified หรือ European Community": data["Country"].isin(["Unspecified", "European Community"]).sum(),
    }
    for name in ["Quantity", "Price"]:
        q1, q3 = sold[name].quantile([0.25, 0.75])
        limit = q3 + 1.5 * (q3 - q1)
        checks[f"{name} สูงกว่า Q3+1.5×IQR ({limit:,.2f}) ในแถวที่ Quantity > 0 และ Price > 0"] = (sold[name] > limit).sum()
    return {name: int(count) for name, count in checks.items()}


def uci_changes(data: pd.DataFrame) -> dict[str, int]:
    """Keys whose attributes take more than one value: candidates for SCD handling."""
    def many(key: str, attribute: str) -> int:
        return int((data.groupby(key)[attribute].nunique() > 1).sum())

    return {
        "ลูกค้าที่มีมากกว่า 1 ประเทศ": many("Customer ID", "Country"),
        "StockCode ที่มีมากกว่า 1 Description": many("StockCode", "Description"),
        "Invoice ที่มีมากกว่า 1 ลูกค้า": many("Invoice", "Customer ID"),
        "Invoice ที่มีมากกว่า 1 ประเทศ": many("Invoice", "Country"),
        "Invoice ที่มีมากกว่า 1 วันเวลา": many("Invoice", "InvoiceDate"),
    }


def profile_uci(raw_dir: Path) -> str:
    path = raw_dir / "online_retail_II.xlsx"
    text = dict.fromkeys(["Invoice", "StockCode", "Description", "Country"], str)
    sheets = pd.read_excel(path, sheet_name=None, dtype=text)
    data, dropped, identical = drop_sheet_overlap(*sheets.values())
    columns = [
        (c, data[c].dtype, int(data[c].isna().sum()), f"{data[c].isna().mean():.2%}", int(data[c].nunique()),
         *((data[c].min(), data[c].max()) if c not in text else ("-", "-")))
        for c in UCI_COLUMNS
    ]
    countries = data.assign(net=data["Quantity"] * data["Price"], geo=data["Country"].map(UCI_TO_GEO))
    linked = countries[countries["geo"].notna()]
    by_country = [
        (name, linked_geo, len(part), f"{len(part) / len(data):.2%}", part["InvoiceDate"].dt.to_period("M").nunique())
        for (name, linked_geo), part in sorted(linked.groupby(["Country", "geo"]), key=lambda item: -len(item[1]))
    ]
    return "\n\n".join([
        "## ไฟล์", table(["ไฟล์", "ไบต์", "SHA-256"], file_rows([path])), download_table(raw_dir),
        "## ชีต",
        table(["ชีต", "แถว", "คอลัมน์", "เริ่ม", "ถึง"],
              [(n, len(s), s.shape[1], s["InvoiceDate"].min(), s["InvoiceDate"].max()) for n, s in sheets.items()]),
        f"รวมสองชีตได้ {sum(map(len, sheets.values())):,} แถว ช่วงวันที่ที่ซ้อนกันมีชีตละ {dropped:,} แถว "
        f"และข้อมูลสองชุดนี้{'เหมือนกันทุกแถว' if identical else '**ไม่เหมือนกันทั้งหมด**'} "
        f"เมื่อเก็บชุดเดียวเหลือ **{len(data):,} แถว** ตัวเลขทั้งหมดด้านล่างนับจากชุดนี้",
        "## คอลัมน์", table(["คอลัมน์", "ชนิด", "ค่าว่าง", "% ว่าง", "ค่าไม่ซ้ำ", "ต่ำสุด", "สูงสุด"], columns),
        "## ผลตรวจคุณภาพ", table(["รายการตรวจ", "แถวที่พบ"], list(uci_checks(data).items())),
        "แถวหนึ่งอาจเข้าหลายข้อ จึงห้ามนำจำนวนมารวมกัน ค่านอกช่วง IQR เป็นเกณฑ์คัดมาตรวจต่อ ไม่ได้แปลว่าผิดเสมอไป",
        "## ความสอดคล้องของคีย์และข้อมูลที่เปลี่ยนค่า", table(["รายการ", "จำนวนคีย์"], list(uci_changes(data).items())),
        "## การเชื่อมกับ Eurostat ด้วยประเทศ",
        table(["Country ใน UCI", "geo", "แถว", "% ของแถว", "เดือนที่มีรายการ"], by_country),
        f"เชื่อมได้ {len(linked):,} แถว ({len(linked) / len(data):.2%}) หรือ {linked['net'].sum() / countries['net'].sum():.2%} "
        f"ของผลรวม Quantity × Price จาก {data['Country'].nunique()} ค่าใน Country",
    ])


def ons_months(path: Path, start: str = "2009-12", end: str = "2011-12") -> tuple[dict[str, str], pd.Series]:
    """Split an ONS time series file into its header fields and the monthly values in range."""
    raw = pd.read_csv(path, header=None, names=["key", "value"], dtype=str, keep_default_na=False)
    month = pd.to_datetime(raw["key"].str.title(), format="%Y %b", errors="coerce")
    values = pd.Series(pd.to_numeric(raw["value"], errors="coerce").values, index=month.dt.strftime("%Y-%m"))
    header = raw[~raw["key"].str.match(r"\d{4}")]
    return dict(zip(header["key"], header["value"])), values[(values.index >= start) & (values.index <= end)]


def profile_ons(raw_dir: Path) -> str:
    paths = [raw_dir / name for name in json.loads((raw_dir / "_downloads.json").read_text(encoding="utf-8"))]
    rows = []
    for path in paths:
        header, values = ons_months(path)
        rows.append((
            header["CDID"], header["Title"], len(values), int(values.isna().sum()), int(values.index.duplicated().sum()),
            f"{values.index.min()} ถึง {values.index.max()}", values.min(), values.max(), header["Release date"],
        ))
    return "\n\n".join([
        "## ไฟล์", table(["ไฟล์", "ไบต์", "SHA-256"], file_rows(paths)), download_table(raw_dir),
        "## ผล profiling (เฉพาะแถวรายเดือน 2009-12 ถึง 2011-12)",
        table(["series", "ชื่อ", "แถว", "ค่าว่าง", "เดือนซ้ำ", "ช่วงเดือน", "ต่ำสุด", "สูงสุด", "ONS เผยแพร่"], rows),
        "ไฟล์ ONS มีส่วนหัวหลายบรรทัด และรวมแถวรายปี รายไตรมาส และรายเดือนไว้ด้วยกัน ต้องเลือกเฉพาะรายเดือนก่อนโหลด",
    ])


PROFILES = {
    "uci": (profile_uci, "online_retail_ii"),
    "eurostat": (profile_eurostat, "eurostat"),
    "ons": (profile_ons, "ons"),
}


def main() -> None:
    if len(sys.argv) != 2 or sys.argv[1] not in PROFILES:
        raise SystemExit(f"usage: python scripts/cs443_profile_sources.py {{{'|'.join(PROFILES)}}}")
    name = sys.argv[1]
    try:
        profile, folder = PROFILES[name]
        body = profile(RAW_DIR / folder)
    except FileNotFoundError as error:
        raise SystemExit(f"Missing {error.filename}; no report written. See docs/cs443/RAW_DATA_README.md")
    report = OUT_DIR / f"profiling_{name}.md"
    header = f"# Profiling: {name}\n\nสร้างจากไฟล์จริงด้วย `python scripts/cs443_profile_sources.py {name}` เมื่อ {date.today()}\n\n"
    report.write_text(header + body + "\n", encoding="utf-8")
    print(f"Wrote {report.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
