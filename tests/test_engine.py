import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src' / 'engine'))
from price import price, year_fraction, day_count_30_360

class BondEngineInvariants(unittest.TestCase):
    def base(self):
        return {'settlement_date':'2026-12-03','maturity_date':'2031-12-03','coupon_rate':'6','yield_pct':'6','frequency':2,'day_count':'ACT/ACT ISDA'}
    def test_clean_plus_accrued_equals_dirty(self):
        r=price(self.base())
        self.assertEqual(Decimal(r['clean_price'])+Decimal(r['accrued_interest']),Decimal(r['dirty_price']))
    def test_future_cashflows_only_and_single_redemption(self):
        r=price(self.base()); flows=r['cash_flows']
        self.assertTrue(all(x['date']>'2026-12-03' for x in flows))
        self.assertEqual(sum(Decimal(x['principal'])>0 for x in flows),1)
        self.assertEqual(Decimal(flows[-1]['principal']),Decimal('100.00'))
    def test_par_on_coupon_date_when_coupon_matches_yield(self):
        r=price(self.base())
        self.assertEqual(r['clean_price'],'100.00')
        self.assertEqual(r['accrued_interest'],'0.00')
    def test_price_falls_when_yield_rises(self):
        x=self.base(); low=price({**x,'yield_pct':'5.99'}); high=price({**x,'yield_pct':'6.01'})
        self.assertGreater(Decimal(low['clean_price']),Decimal(high['clean_price']))
    def test_act_365_fixed_leap_span(self):
        self.assertEqual(year_fraction(date(2024,1,1),date(2025,1,1),'ACT/365F'),Decimal(366)/Decimal(365))
    def test_30_360_us_february_end_rule(self):
        self.assertEqual(day_count_30_360(date(2024,2,29),date(2024,3,31)),Decimal(30)/Decimal(360))
    def test_rejects_maturity_at_settlement(self):
        x=self.base(); x['maturity_date']=x['settlement_date']
        with self.assertRaises(ValueError): price(x)

if __name__ == '__main__': unittest.main()
