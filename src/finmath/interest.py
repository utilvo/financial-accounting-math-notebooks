"""
Compound interest, Effective Annual Rate (EAR), and CFPB Regulation DD APY.

Regulatory References:
- CFPB Regulation DD (12 CFR Part 1030, Appendix A): Annual Percentage Yield
  disclosure formula: APY = 100 * [(1 + Interest / Principal)^(365 / Days) - 1].
- SEC Investor.gov: Standard periodic compound interest methodology.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import Union

getcontext().prec = 28

NumberLike = Union[int, float, str, Decimal]
CENT = Decimal("0.01")
BPS4 = Decimal("0.0001")


def _d(value: NumberLike) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _q2(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class CompoundResult:
    principal: Decimal
    nominal_rate: Decimal
    periods_per_year: int
    years: Decimal
    ending_balance: Decimal
    interest_earned: Decimal
    ear: Decimal


def effective_annual_rate(nominal_rate: NumberLike, periods_per_year: int) -> Decimal:
    """Compute exact mathematical Effective Annual Rate: (1 + r/n)^n - 1."""
    r = _d(nominal_rate)
    n = int(periods_per_year)
    if n <= 0:
        raise ValueError("periods_per_year must be positive")
    return (Decimal("1") + r / Decimal(n)) ** n - Decimal("1")


def compound_interest(
    principal: NumberLike,
    nominal_rate: NumberLike,
    periods_per_year: int,
    years: NumberLike,
) -> CompoundResult:
    """Compute periodic compound interest using exact Decimal arithmetic."""
    p = _d(principal)
    r = _d(nominal_rate)
    t = _d(years)
    n = int(periods_per_year)
    if p < 0 or n <= 0 or t < 0:
        raise ValueError("principal and years must be >= 0; periods_per_year > 0")

    exponent = n * t
    if exponent != int(exponent):
        factor = Decimal(str((1.0 + float(r) / n) ** float(exponent)))
    else:
        factor = (Decimal("1") + r / Decimal(n)) ** int(exponent)

    ending = _q2(p * factor)
    interest = _q2(ending - p)
    ear = effective_annual_rate(r, n).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    return CompoundResult(
        principal=_q2(p),
        nominal_rate=r,
        periods_per_year=n,
        years=t,
        ending_balance=ending,
        interest_earned=interest,
        ear=ear,
    )


def reg_dd_apy(
    principal: NumberLike,
    interest_earned: NumberLike,
    days_in_term: int,
) -> Decimal:
    """
    CFPB Regulation DD (12 CFR Part 1030, Appendix A) Annual Percentage Yield (%).

    Note: Mathematical EAR assumes uniform periodic compounding over an idealized
    year, whereas Reg DD APY standardizes U.S. deposit disclosures over a 365-day
    year using actual earned interest and actual days in term, rounded to 2 decimal
    places (percentage points, e.g., 5.12 for 5.12%).
    """
    p = _d(principal)
    i = _d(interest_earned)
    if p <= 0 or days_in_term <= 0:
        raise ValueError("principal and days_in_term must be positive")
    ratio = float(Decimal("1") + (i / p))
    apy_pct = 100.0 * (ratio ** (365.0 / float(days_in_term)) - 1.0)
    return _q2(Decimal(str(apy_pct)))


def continuous_compounding(
    principal: NumberLike,
    nominal_rate: NumberLike,
    years: NumberLike,
) -> Decimal:
    """Continuous compounding limit: P * exp(r * t), rounded to exact cents."""
    p = _d(principal)
    r = float(_d(nominal_rate))
    t = float(_d(years))
    return _q2(p * Decimal(str(math.exp(r * t))))
