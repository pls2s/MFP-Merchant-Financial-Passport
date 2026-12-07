"""Download the CS443 raw sources: UCI Online Retail II, Eurostat and ONS.

Run from the repository root: python scripts/cs443_fetch_sources.py
Files are stored unchanged in data/raw/ (gitignored). The URL and download date of
each file go to _downloads.json next to it. An existing UCI file is not downloaded again.
"""

import io
import json
import zipfile
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
UCI_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
ONS = "https://www.ons.gov.uk/generator?format=csv&uri=/businessindustryandtrade/retailindustry/timeseries"
# Eurostat geo codes of the UCI countries used for the country-level join
COUNTRIES = ["UK", "IE", "DE", "FR", "NL", "ES", "BE", "PT", "SE", "IT"]
PERIOD = [("geo", c) for c in COUNTRIES] + [("sinceTimePeriod", "2009-12"), ("untilTimePeriod", "2011-12"), ("lang", "EN")]
EUROSTAT_SERIES = {
    "ei_bsco_m": [("indic", "BS-CSMCI"), ("s_adj", "SA")],
    "prc_hicp_midx": [("unit", "I15"), ("coicop", "CP00")],
}
ONS_SERIES = ["j596", "j4mc"]


def get(url: str) -> bytes:
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as response:
        return response.read()


def save(folder: str, files: dict[str, tuple[str, bytes]]) -> None:
    out = RAW_DIR / folder
    out.mkdir(parents=True, exist_ok=True)
    for name, (_, body) in files.items():
        (out / name).write_bytes(body)
        print(f"{folder}/{name}: {len(body):,} bytes")
    log = {name: {"url": url, "downloaded": date.today().isoformat()} for name, (url, _) in files.items()}
    (out / "_downloads.json").write_text(json.dumps(log, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    if not (RAW_DIR / "online_retail_ii" / "_downloads.json").exists():
        archive = zipfile.ZipFile(io.BytesIO(get(UCI_URL)))
        save("online_retail_ii", {"online_retail_II.xlsx": (UCI_URL, archive.read("online_retail_II.xlsx"))})

    eurostat = {}
    for code, filters in EUROSTAT_SERIES.items():
        url = f"{EUROSTAT}/{code}?{urlencode(filters + PERIOD)}"
        body = get(url)
        if not json.loads(body).get("value"):
            raise SystemExit(f"{code}: no values returned")
        eurostat[f"{code}.json"] = (url, body)
    save("eurostat", eurostat)

    ons = {}
    for code in ONS_SERIES:
        url = f"{ONS}/{code}/drsi"
        body = get(url)
        if not body.startswith(b'"Title"'):
            raise SystemExit(f"{code}: not an ONS time series file")
        ons[f"{code}.csv"] = (url, body)
    save("ons", ons)


if __name__ == "__main__":
    main()
