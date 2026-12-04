import random
import sys
import unittest
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src' / 'engine'))
from price import price

BOND = dict(settlement_date='2008-02-15', maturity_date='2017-11-15',
            coupon_rate='5.75', yield_pct='6.5', frequency=2, day_count='30/360 US')


class PricingReview(unittest.TestCase):
    def test_excel_price_reference(self):
        result = price(BOND)
        self.assertEqual(result['clean_price'], '94.63')
        self.assertEqual(result['accrued_interest'], '1.44')

    def test_seeded_midperiod_reconciliation(self):
        rng = random.Random(740)
        for _ in range(160):
            bond = dict(BOND, settlement_date=str(date(2008, 1, 1) + timedelta(days=rng.randrange(365))),
                        yield_pct=str(rng.randrange(1000)/100), frequency=rng.choice([1, 2, 4, 12]))
            result = price(bond)
            self.assertEqual(result, price(bond))
            self.assertEqual(Decimal(result['dirty_price']), Decimal(result['clean_price']) + Decimal(result['accrued_interest']))

    def test_invalid_inputs(self):
        for key, value in [('frequency', True), ('frequency', 2.9), ('coupon_rate', '1e30'),
                           ('yield_pct', 'Infinity'), ('yield_pct', 'NaN'), ('yield_pct', 1000000)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                price(dict(BOND, **{key:value}))

    def test_one_year_zero_coupon_risk_and_yield(self):
        result = price(dict(BOND, settlement_date='2026-01-01', maturity_date='2027-01-01',
                            frequency=1, coupon_rate=0, yield_pct=0, target_clean_price=100))
        self.assertAlmostEqual(float(result['implied_yield_pct']), 0, places=5)
        self.assertEqual(float(result['modified_duration']), 1)
        self.assertEqual(float(result['convexity']), 2)
