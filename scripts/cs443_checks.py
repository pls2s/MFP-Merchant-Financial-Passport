"""Validate both grains, then publish the eight SQLite result sets."""
import re
from pathlib import Path
import pandas as pd

KEYS = dict(date="date", month="month", time="time_of_day", product="product",
            customer="customer", country="country", indicator="market_indicator")


def verify(db, out):
    def scalar(sql):
        return db.execute(sql).fetchone()[0]

    evidence = {}
    def check(name, actual, expected):
        if actual != expected:
            raise ValueError(f"{name}: {actual} != {expected}")
        evidence[name] = actual

    for key, dim in KEYS.items():
        table = 'dim_' + dim
        if key in ('date','month','time'):
            db.execute(f"INSERT INTO {table} ({key}_key) SELECT -1 WHERE NOT EXISTS (SELECT 1 FROM {table} WHERE {key}_key=-1)")
        db.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS ux_{key} ON {table}({key}_key)")
        check('unknown_'+key, scalar(f'SELECT count(*) FROM {table} WHERE {key}_key=-1'),1)
    for fact, keys in [('sales_line','date time product customer country'),('market_monthly','month country indicator')]:
        for key in keys.split():
            check(f'orphan_{fact}_{key}',scalar(f"""SELECT count(*) FROM fact_{fact} f
                LEFT JOIN dim_{KEYS[key]} d USING({key}_key) WHERE d.{key}_key IS NULL"""),0)
    check('bad_scd',scalar("""WITH versions AS (
        SELECT *,lead(valid_from) OVER(PARTITION BY customer_id ORDER BY valid_from) nxt
        FROM dim_customer WHERE customer_key<>-1)
        SELECT count(*) FROM versions WHERE valid_from>=valid_to OR
        is_current<>(nxt IS NULL) OR valid_to<>coalesce(nxt,'9999-12-31 23:59:59')"""),0)
    check('market_rows',scalar('SELECT count(*) FROM fact_market_monthly'),300)
    check('market_series',scalar('''SELECT count(*) FROM (SELECT country_key,indicator_key
        FROM fact_market_monthly WHERE indicator_value IS NOT NULL AND country_key<>-1
        GROUP BY 1,2 HAVING count(distinct month_key)=25)'''),12)
    check('dq_rules',scalar('SELECT count(distinct rule_id) FROM dq_log'),10)
    check('dq_dimensions',scalar('SELECT count(distinct dimension) FROM dq_log'),4)
    for t in ['stg_uci_sales','err_sales','fact_sales_line','agg_sales_month_country_product_group']:
        evidence[t]=scalar('SELECT count(*) FROM '+t)
    check('accounted',evidence['err_sales']+evidence['fact_sales_line'],evidence['stg_uci_sales'])
    check('balance_mills',scalar('''SELECT (SELECT SUM(round(quantity*price*1000)) FROM stg_uci_sales)
            -(SELECT coalesce(SUM(round(quantity*price*1000)),0) FROM err_sales)
            -(SELECT SUM(round(line_amount*1000)) FROM fact_sales_line)'''),0)
    check('aggregate_lines',scalar('SELECT sum(line_count) FROM agg_sales_month_country_product_group'),evidence['fact_sales_line'])
    check('aggregate_mills',scalar('''SELECT (SELECT sum(round(net_sales*1000)) FROM agg_sales_month_country_product_group)
         -(SELECT sum(round(line_amount*1000)) FROM fact_sales_line)'''),0)
    pd.read_sql_query("""SELECT s.stock_code, count(*) staging_rows,
        coalesce(r.product_group,'quarantine only') AS disposition
        FROM stg_uci_sales s LEFT JOIN ref_stock_code_group r USING(stock_code)
        WHERE s.stock_code NOT GLOB '[0-9][0-9][0-9][0-9][0-9]*'
        GROUP BY s.stock_code,r.product_group ORDER BY s.stock_code""",db).to_csv(
        out/'stock_code_audit.csv',index=False,encoding='utf-8-sig')
    db.commit()
    queries = re.split(r'^-- Q([1-8]) ', Path('sql/olap_queries.sql').read_text(),flags=re.M)
    check('query_count',len(queries[1::2]),8)
    for number, section in zip(queries[1::2],queries[2::2]):
        result=pd.read_sql_query(section.split('\n',1)[1],db)
        if result.empty:
            raise ValueError('Empty Q'+number)
        if number in ('7','8'):
            check('months_Q'+number,len(result.dropna()),12)
        if number=='1':
            for col in ['quarter','month_key','is_full_month']:
                result[col]=result[col].astype('Int64')
        result.to_csv(out/f'Q{number}.csv',index=False,encoding='utf-8-sig')
    pd.Series(evidence,name='actual').to_csv(out/'checks.csv',index_label='check')
    pd.read_sql_query("""SELECT * FROM dim_customer WHERE customer_id IN
        (SELECT customer_id FROM dim_customer GROUP BY customer_id HAVING count(*)>1)
        ORDER BY customer_id,valid_from""",db).to_csv(out/'scd_examples.csv',index=False)
    (out/'schema.sql').write_text('\n'.join(row[0]+';' for row in db.execute(
        "SELECT sql FROM sqlite_master WHERE sql IS NOT NULL ORDER BY type DESC")))
