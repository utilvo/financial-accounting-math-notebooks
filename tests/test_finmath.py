"""Comprehensive exact-Decimal test suite for utilvo-finmath."""

import json
import pathlib
import unittest
from decimal import Decimal

from finmath import (
    amortization_schedule,
    book_vs_tax_deferred_tax,
    break_even_analysis,
    compound_interest,
    continuous_compounding,
    double_declining_balance,
    effective_annual_rate,
    level_payment,
    macrs_gds,
    margin_and_markup,
    margin_to_markup,
    markup_to_margin,
    mortgage_points_analysis,
    operating_leverage,
    reg_dd_apy,
    straight_line,
    sum_of_years_digits,
)

GOLDEN_PATH = pathlib.Path(__file__).resolve().parents[1] / "benchmarks" / "golden_vectors.json"


class TestInterest(unittest.TestCase):
    def test_monthly_compound_interest(self):
        res = compound_interest("10000", "0.05", 12, 10)
        self.assertEqual(res.ending_balance, Decimal("16470.09"))
        self.assertEqual(res.interest_earned, Decimal("6470.09"))
        self.assertEqual(res.ear, Decimal("0.051162"))

    def test_continuous_limit_exceeds_daily(self):
        daily = compound_interest("10000", "0.05", 365, 10).ending_balance
        cont = continuous_compounding("10000", "0.05", 10)
        self.assertGreater(cont, daily)

    def test_reg_dd_apy_365_days(self):
        self.assertEqual(reg_dd_apy("10000", "511.62", 365), Decimal("5.12"))

    def test_reg_dd_apy_fractional_term_differs_from_simple_annualized(self):
        apy_182 = reg_dd_apy("10000", "248.50", 182)
        self.assertEqual(apy_182, Decimal("5.05"))

    def test_ear_invalid_n_raises(self):
        with self.assertRaises(ValueError):
            effective_annual_rate("0.05", 0)


class TestAmortization(unittest.TestCase):
    def test_30yr_mortgage_exact_penny_reconciliation(self):
        sched = amortization_schedule("308000", "0.0675", 360)
        self.assertEqual(sched.monthly_payment, Decimal("1997.68"))
        self.assertEqual(sched.actual_months, 360)
        self.assertEqual(sched.schedule[-1].ending_balance, Decimal("0.00"))
        total_prin = sum((r.principal for r in sched.schedule), Decimal("0.00"))
        self.assertEqual(total_prin, Decimal("308000.00"))

    def test_zero_interest_loan(self):
        self.assertEqual(level_payment("12000", "0", 12), Decimal("1000.00"))
        sched = amortization_schedule("12000", "0", 12)
        self.assertEqual(sched.total_interest, Decimal("0.00"))
        self.assertEqual(sched.schedule[-1].ending_balance, Decimal("0.00"))

    def test_extra_payment_shortens_term_and_reduces_interest(self):
        base = amortization_schedule("308000", "0.0675", 360)
        accel = amortization_schedule("308000", "0.0675", 360, extra_monthly="250")
        self.assertLess(accel.actual_months, base.actual_months)
        self.assertLess(accel.total_interest, base.total_interest)
        self.assertEqual(accel.schedule[-1].ending_balance, Decimal("0.00"))

    def test_mortgage_points_5yr_duplex_analysis(self):
        res = mortgage_points_analysis("308000", "0.0675", "0.06375", "1.5", 360, 60, "0.045")
        self.assertEqual(res.points_cost, Decimal("4620.00"))
        self.assertEqual(res.monthly_savings, Decimal("76.16"))
        self.assertEqual(res.simple_breakeven_months, Decimal("60.7"))
        # Lower rate retires extra principal, creating positive balance equity diff at month 60
        self.assertGreater(res.ending_balance_diff, Decimal("0.00"))
        self.assertGreater(res.net_nominal_advantage_at_hold, Decimal("0.00"))

    def test_mortgage_points_short_3yr_refi_is_negative_npv(self):
        res = mortgage_points_analysis("308000", "0.0675", "0.06375", "1.5", 360, 36, "0.045")
        self.assertLess(res.npv_advantage_at_hold, Decimal("0.00"))


class TestDepreciation(unittest.TestCase):
    def test_straight_line_exact_salvage(self):
        rows = straight_line("25000", "2500", 5)
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[0].depreciation_expense, Decimal("4500.00"))
        self.assertEqual(rows[-1].ending_book_value, Decimal("2500.00"))
        self.assertEqual(rows[-1].accumulated_depreciation, Decimal("22500.00"))

    def test_ddb_with_salvage_respects_floor_and_optimal_rule(self):
        rows = double_declining_balance("25000", "2500", 5, switch_to_straight_line=True)
        self.assertEqual(rows[0].depreciation_expense, Decimal("10000.00"))
        self.assertEqual(rows[1].depreciation_expense, Decimal("6000.00"))
        self.assertEqual(rows[2].depreciation_expense, Decimal("3600.00"))
        # Year 4: DDB ($2,160) > remaining SL ($2,900/2 = $1,450), so Year 4 stays on DDB
        self.assertEqual(rows[3].depreciation_expense, Decimal("2160.00"))
        self.assertEqual(rows[4].depreciation_expense, Decimal("740.00"))
        self.assertEqual(rows[-1].ending_book_value, Decimal("2500.00"))

    def test_ddb_zero_salvage_switches_optimally_in_year_4(self):
        rows = double_declining_balance("25000", "0", 5, switch_to_straight_line=True)
        # Year 4: remaining SL ($5,400/2 = $2,700) > DDB ($2,160) -> optimal switch in Year 4
        self.assertEqual(rows[3].depreciation_expense, Decimal("2700.00"))
        self.assertEqual(rows[4].depreciation_expense, Decimal("2700.00"))
        self.assertIn("Switched", rows[3].method_note)
        self.assertEqual(rows[-1].ending_book_value, Decimal("0.00"))

    def test_syd_reconciles_to_salvage(self):
        rows = sum_of_years_digits("25000", "2500", 5)
        self.assertEqual(rows[0].depreciation_expense, Decimal("7500.00"))
        self.assertEqual(rows[-1].ending_book_value, Decimal("2500.00"))

    def test_irs_pub_946_macrs_5yr_full_recovery_zero_salvage(self):
        rows = macrs_gds("25000", 5)
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0].depreciation_expense, Decimal("5000.00"))
        self.assertEqual(rows[1].depreciation_expense, Decimal("8000.00"))
        self.assertEqual(rows[-1].ending_book_value, Decimal("0.00"))
        self.assertEqual(rows[-1].accumulated_depreciation, Decimal("25000.00"))

    def test_all_macrs_classes_sum_to_100_percent(self):
        for cls in (3, 5, 7, 10):
            rows = macrs_gds("100000", cls)
            self.assertEqual(rows[-1].accumulated_depreciation, Decimal("100000.00"))
            self.assertEqual(rows[-1].ending_book_value, Decimal("0.00"))

    def test_asc740_deferred_tax_reconciles(self):
        rows = book_vs_tax_deferred_tax("25000", "2500", 5, tax_rate="0.21")
        self.assertEqual(len(rows), 6)
        # Final cumulative diff equals book salvage ($2,500) since tax depreciates to $0
        self.assertEqual(rows[-1].cumulative_difference, Decimal("2500.00"))
        self.assertEqual(rows[-1].deferred_tax_liability, Decimal("525.00"))


class TestMarginsAndBenchmarks(unittest.TestCase):
    def test_margin_and_markup(self):
        res = margin_and_markup("125.00", "80.00")
        self.assertEqual(res.gross_profit, Decimal("45.00"))
        self.assertEqual(res.gross_margin_pct, Decimal("36.00"))
        self.assertEqual(res.markup_pct, Decimal("56.25"))

    def test_margin_markup_roundtrip(self):
        self.assertEqual(margin_to_markup("50"), Decimal("100.00"))
        self.assertEqual(markup_to_margin("100"), Decimal("50.00"))
        self.assertEqual(margin_to_markup("25"), Decimal("33.33"))

    def test_breakeven_and_operating_leverage(self):
        be = break_even_analysis("45000", "125.00", "80.00")
        self.assertEqual(be.breakeven_units, Decimal("1000.00"))
        self.assertEqual(be.breakeven_revenue, Decimal("125000.00"))
        dol = operating_leverage("2000", "125.00", "80.00", "45000")
        self.assertEqual(dol, Decimal("2.00"))

    def test_golden_vectors_json_matches_library(self):
        data = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
        c = compound_interest(**data["compound_interest"]["input"])
        self.assertEqual(str(c.ending_balance), data["compound_interest"]["expected"]["ending_balance"])
        a = amortization_schedule(**data["amortization"]["input"])
        self.assertEqual(str(a.monthly_payment), data["amortization"]["expected"]["monthly_payment"])
        ddb = double_declining_balance(**data["depreciation_ddb_switch"]["input"])
        self.assertEqual([str(r.depreciation_expense) for r in ddb], data["depreciation_ddb_switch"]["expected_expenses"])
        macrs = macrs_gds(**data["depreciation_macrs_5yr"]["input"])
        self.assertEqual([str(r.depreciation_expense) for r in macrs], data["depreciation_macrs_5yr"]["expected_expenses"])


if __name__ == "__main__":
    unittest.main()
