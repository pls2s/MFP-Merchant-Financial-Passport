"""Facts behind docs/cs443/BUSINESS_QUESTIONS.md: can each proposed question be answered?

Run from the repository root:  python -W ignore scripts/cs443_bq_facts.py
Needs the files from python scripts/cs443_fetch_sources.py (UCI, Eurostat, ONS).
Counts only (coverage, keys, calendar). No business results: those come from the warehouse.
Rows are the 1,044,848 left after keeping one copy of 2010-12-01..2010-12-09, as in
docs/cs443/profiling_uci.md. "Sales row" below is only the proposal in the doc
(invoice all digits, Quantity > 0, Price > 0); the group decides the real rule (D-06).
"""

import json
import re
from pathlib import Path

import pandas as pd

RAW = Path("data/raw")

xl = pd.read_excel(RAW / "online_retail_ii/online_retail_II.xlsx", sheet_name=None)
a, b = xl["Year 2009-2010"], xl["Year 2010-2011"]
overlap = a.InvoiceDate >= b.InvoiceDate.min()
d = pd.concat([a[~overlap], b], ignore_index=True)
d["Invoice"] = d.Invoice.astype(str)
d["StockCode"] = d.StockCode.astype(str)
d["amount"] = d.Quantity * d.Price
d["cancel"] = d.Invoice.str.startswith("C")
d["digits"] = d.Invoice.str.fullmatch(r"\d+")
d["sale"] = d.digits & (d.Quantity > 0) & (d.Price > 0)
d["month"] = d.InvoiceDate.dt.to_period("M")
d["day"] = d.InvoiceDate.dt.normalize()
cid = d["Customer ID"].notna()
print("rows:", len(d), "| columns:", list(a.columns))

print("\n== calendar")
months = d.month.value_counts().sort_index()
print("months:", len(months), months.index.min(), "to", months.index.max(), "| last day:", d.InvoiceDate.max().date())
print("days with rows in 2011-12:", d.loc[d.month == months.index.max(), "day"].nunique())
print("distinct days with rows:", d.day.nunique())
wd = d.InvoiceDate.dt.dayofweek
print("rows by weekday (0 = Monday):", wd.value_counts().sort_index().to_dict())
print("days with rows by weekday:", d.groupby(wd).day.nunique().to_dict())
print("Saturday dates:", sorted(str(x.date()) for x in d.loc[wd == 5, "day"].unique()))
print("hours with rows:", sorted(d.InvoiceDate.dt.hour.unique().tolist()))
full = [m for m in months.index if m != months.index.max()]
yoy = [m for m in full if (m - 12) in set(full)]
print("full months:", len(full), "| YoY months:", len(yoy), yoy[0], "to", yoy[-1])

print("\n== invoices")
kind = d.Invoice.str[0].where(~d.digits, "digit")
inv = d.groupby(kind).Invoice.nunique()
print("invoices:", d.Invoice.nunique(), "| by first character:", inv.to_dict())
adj = d[~d.digits & ~d.cancel]
print("non-digit, non-C rows:", len(adj), "| StockCode:", adj.StockCode.unique().tolist(),
      "| descriptions:", adj.Description.unique().tolist(), "| sum Q*P: %.2f" % adj.amount.sum(),
      "| with Customer ID:", int(adj["Customer ID"].notna().sum()))
print("invoices with more than one timestamp:", int((d.groupby("Invoice").InvoiceDate.nunique() > 1).sum()))

print("\n== customers")
print("stock codes:", d.StockCode.nunique(), "| customers:", d["Customer ID"].nunique(), "| countries:", d.Country.nunique())
print("rows with Customer ID: %d (%.2f%%)" % (cid.sum(), cid.mean() * 100))
print("share of sum(Q*P) over all rows with Customer ID: %.2f%%" % (d.loc[cid, "amount"].sum() / d.amount.sum() * 100))
s = d[d.sale]
print("share of proposed gross sales with Customer ID: %.2f%%" % (s.loc[s["Customer ID"].notna(), "amount"].sum() / s.amount.sum() * 100))
first_any = d[cid].groupby("Customer ID").month.min()
first_sale = s[s["Customer ID"].notna()].groupby("Customer ID").month.min()
print("customers first seen 2009-12, any row:", int((first_any == pd.Period("2009-12")).sum()),
      "| first sale 2009-12:", int((first_sale == pd.Period("2009-12")).sum()),
      "| customers with no sale row:", len(set(first_any.index) - set(first_sale.index)))
multi = d[cid].groupby("Customer ID").Country.nunique()
print("customers with more than 1 country:", int((multi > 1).sum()))
for c in multi[multi > 1].index:
    seq = d[d["Customer ID"] == c].sort_values(["InvoiceDate", "Invoice"], kind="stable").Country
    print(f"  customer {int(c)}: {seq.unique().tolist()} | changes over time: {int((seq != seq.shift()).sum() - 1)}")

print("\n== StockCode not starting with 5 digits")
odd = d[~d.StockCode.str.match(r"^\d{5}")]
print("rows:", len(odd), "| codes:", odd.StockCode.nunique())
print(odd.groupby("StockCode").Description.first().to_string())

print("\n== cancellation amount by code type (all invoices starting with C)")
c = d[d.cancel]
total = -c.amount.sum()
nonprod = -c.loc[~c.StockCode.str.match(r"^\d{5}"), "amount"].sum()
print("cancellation amount: %.0f | from codes not starting with 5 digits: %.0f (%.1f%%)" % (total, nonprod, nonprod / total * 100))
print("largest cancellation codes:", (-c.groupby("StockCode").amount.sum()).sort_values(ascending=False).head(6).round(0).to_dict())

print("\n== countries")
by = d.groupby("Country").agg(rows=("Invoice", "size"), months=("month", "nunique"),
                               customers=("Customer ID", "nunique")).sort_values("rows", ascending=False)
print(by.head(12).to_string())
print("countries present in all 25 months:", int((by.months == 25).sum()))

print("\n== external series")
for name in ("ei_bsco_m", "prc_hicp_midx"):
    j = json.loads((RAW / f"eurostat/{name}.json").read_text(encoding="utf-8"))
    cells = 1
    for n in j["size"]:
        cells *= n
    print(name, "| geo:", list(j["dimension"]["geo"]["category"]["index"]),
          "| months:", len(j["dimension"]["time"]["category"]["index"]),
          "| filled values:", len(j["value"]), "of", cells)
for name in ("j596", "j4mc"):
    lines = (RAW / f"ons/{name}.csv").read_text(encoding="utf-8").splitlines()
    rows = [l.replace('"', "").split(",", 1) for l in lines]
    monthly = pd.DataFrame([r for r in rows if re.fullmatch(r"\d{4} [A-Z]{3}", r[0])], columns=["period", "value"])
    monthly["month"] = pd.PeriodIndex(pd.to_datetime(monthly.period, format="%Y %b"), freq="M")
    window = monthly[(monthly.month >= pd.Period("2009-12")) & (monthly.month <= pd.Period("2011-12"))]
    print(name, "|", lines[0], "| monthly rows 2009-12..2011-12:", len(window))
