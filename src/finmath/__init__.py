"""
finmath: Exact-Decimal Financial & Accounting Calculation Library.

Uses Python's standard-library ``decimal.Decimal`` with ``ROUND_HALF_UP``
to eliminate IEEE-754 binary floating-point penny drift across regulatory
amortization, interest disclosure, depreciation, and margin schedules.
"""

from .interest import (
    compound_interest,
    effective_annual_rate,
    reg_dd_apy,
    continuous_compounding,
)
from .amortization import (
    level_payment,
    amortization_schedule,
    mortgage_points_analysis,
)
from .depreciation import (
    straight_line,
    double_declining_balance,
    sum_of_years_digits,
    macrs_gds,
    book_vs_tax_deferred_tax,
)
from .margins import (
    margin_and_markup,
    margin_to_markup,
    markup_to_margin,
    break_even_analysis,
    operating_leverage,
)

__all__ = [
    "compound_interest",
    "effective_annual_rate",
    "reg_dd_apy",
    "continuous_compounding",
    "level_payment",
    "amortization_schedule",
    "mortgage_points_analysis",
    "straight_line",
    "double_declining_balance",
    "sum_of_years_digits",
    "macrs_gds",
    "book_vs_tax_deferred_tax",
    "margin_and_markup",
    "margin_to_markup",
    "markup_to_margin",
    "break_even_analysis",
    "operating_leverage",
]
