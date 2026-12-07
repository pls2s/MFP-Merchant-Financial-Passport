"""Checks the profiling counts on a tiny made-up sample (not real data)."""

import pandas as pd

from scripts.cs443_profile_sources import (
    drop_sheet_overlap,
    eurostat_frame,
    ons_months,
    uci_changes,
    uci_checks,
)


def test_eurostat_keeps_missing_months():
    data = {
        "id": ["indic", "time"],
        "dimension": {
            "indic": {"category": {"index": {"X": 0, "Y": 1}}},
            "time": {"category": {"index": {"2013-01": 0, "2013-02": 1}}},
        },
        "value": {"0": 1.5, "3": 2.5},
        "status": {"3": "p"},
    }
    frame = eurostat_frame(data)
    assert frame["value"].isna().tolist() == [False, True, True, False]
    assert frame.iloc[3].tolist() == ["Y", "2013-02", 2.5, "p"]


def uci_sheet(rows):
    columns = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"]
    return pd.DataFrame(rows, columns=columns).astype({"InvoiceDate": "datetime64[ns]"})


def test_uci_overlap_is_counted_once():
    shared = ("2", "10002", "CUP", 1, "2010-12-01 09:00", 2.0, 1.0, "France")
    first = uci_sheet([("1", "10001", "MUG", 1, "2010-11-30 09:00", 2.0, 1.0, "Spain"), shared])
    second = uci_sheet([shared, ("C3", "POST", None, -1, "2010-12-02 09:00", 0.0, None, "Unspecified")])
    data, dropped, identical = drop_sheet_overlap(first, second)
    assert (len(data), dropped, identical) == (3, 1, True)
    checks = uci_checks(data)
    for name in ["Customer ID ว่าง", "Description ว่าง", "ใบยกเลิก (Invoice ขึ้นต้นด้วย C)", "Price = 0", "StockCode ไม่ขึ้นต้นด้วยเลข 5 หลัก"]:
        assert checks[name] == 1
    assert checks["แถวซ้ำทั้งแถว"] == checks["Quantity ≤ 0 แต่ไม่ใช่ใบยกเลิก"] == 0
    assert uci_changes(data)["ลูกค้าที่มีมากกว่า 1 ประเทศ"] == 1


def test_ons_keeps_only_months_in_range(tmp_path):
    path = tmp_path / "x.csv"
    path.write_text('"Title","Sales"\n"CDID","X"\n"2010","9"\n"2010 Q1","8"\n"2009 NOV","1"\n"2009 DEC","2.5"\n"2010 JAN","3"\n')
    header, values = ons_months(path)
    assert header["CDID"] == "X"
    assert values.to_dict() == {"2009-12": 2.5, "2010-01": 3.0}
