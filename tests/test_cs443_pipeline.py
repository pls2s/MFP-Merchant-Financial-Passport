import sqlite3
import unittest
from scripts import cs443_etl_staging_dq as etl
import pandas as pd


class QualityTests(unittest.TestCase):
    def test_overlapping_errors_and_credit_notes(self):
        rows = [
            ('1',1,0), ('1',1,0), ('C2',-1,9), ('C3',1,9),
            ('A4',1,-5), ('5',1,8), ('5',1,8)
        ]
        df = pd.DataFrame(rows, columns=['invoice','quantity','price'])
        df = df.assign(stock_code='B', description='item', customer_id=None,
                       invoice_date='2010-05-01',country='EIRE',
                       source_sheet='test',source_row=range(len(rows)))
        with sqlite3.connect(':memory:') as db:
            df.to_sql('stg_uci_sales',db,index=False)
            etl.run_dq_and_quarantine(df,etl.load_config(),db)
            self.assertEqual(set(db.execute("select invoice from clean_sales")),
                             {('C2',), ('A4',), ('5',)})
            self.assertEqual(db.execute('select count(*) from err_sales').fetchone()[0],4)
            self.assertEqual(db.execute('select rule_id from err_sales where source_row=1').fetchone()[0],
                             'DQ-01;DQ-04')
