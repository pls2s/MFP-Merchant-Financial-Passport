"""Build an offline dashboard from the CS443 SQLite warehouse and OLAP exports."""
import argparse
import csv
import json
import sqlite3
from pathlib import Path

from plotly.offline import get_plotlyjs

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs/cs443/dashboard"

QUERIES = {
    "products": """
        SELECT month_key, country_name, stock_code, ROUND(SUM(line_amount), 3)
        FROM mart_sales GROUP BY month_key, country_name, stock_code
    """,
    "orders": """
        SELECT month_key, country_name, invoice, date_key, day_of_week_num,
               CASE WHEN time_key < 6 THEN 0 WHEN time_key < 12 THEN 1
                    WHEN time_key < 17 THEN 2 ELSE 3 END,
               ROUND(SUM(line_amount), 3)
        FROM mart_sales WHERE is_cancellation = 0
        GROUP BY month_key, country_name, invoice, date_key, day_of_week_num, 6
    """,
    "totals": """
        SELECT month_key, country_name, is_full_month, ROUND(SUM(line_amount), 3),
               ROUND(-SUM(CASE WHEN is_cancellation = 1 THEN line_amount ELSE 0 END), 3)
        FROM mart_sales GROUP BY month_key, country_name, is_full_month
    """,
    "customers": """
        WITH sales AS (
            SELECT month_key, country_name, customer_id, ROUND(SUM(line_amount), 3) AS gross
            FROM mart_sales WHERE is_cancellation = 0 AND customer_id IS NOT NULL
            GROUP BY month_key, country_name, customer_id
        ), first_purchase AS (
            SELECT customer_id, MIN(month_key) AS first_month FROM sales GROUP BY customer_id
        )
        SELECT month_key, country_name, sales.customer_id, first_month, gross
        FROM sales JOIN first_purchase USING (customer_id)
    """,
    "dates": """
        SELECT month_key, date_key, day_of_week_num, day_of_week_th
        FROM dim_date WHERE has_sales = 1 ORDER BY date_key
    """,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--warehouse", type=Path, default=ROOT / "data/warehouse")
    parser.add_argument("--output", type=Path, default=ROOT / "data/warehouse/dashboard.html")
    args = parser.parse_args()
    database = args.warehouse / "cs443_dw.db"
    with sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True) as connection:
        data = {key: connection.execute(query).fetchall() for key, query in QUERIES.items()}
    for question in ("Q4", "Q6", "Q7", "Q8"):
        with (args.warehouse / "exports" / f"{question}.csv").open(encoding="utf-8-sig") as source:
            data[question] = list(csv.DictReader(source))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = (ASSETS / "index.html").read_text(encoding="utf-8")
    html = html.replace("/* PLOTLY */", get_plotlyjs(), 1)
    html = html.replace("/* DATA */", payload, 1).replace(
        "/* DASHBOARD */", (ASSETS / "dashboard.js").read_text(encoding="utf-8"), 1
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
