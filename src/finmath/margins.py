"""
Gross / Net Margin vs. Markup conversion, Break-Even Analysis,
and Degree of Operating Leverage (DOL).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import Union

getcontext().prec = 28

NumberLike = Union[int, float, str, Decimal]
CENT = Decimal("0.01")
PCT2 = Decimal("0.01")


def _d(value: NumberLike) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _q2(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class MarginMarkupResult:
    revenue: Decimal
    cost: Decimal
    gross_profit: Decimal
    gross_margin_pct: Decimal
    markup_pct: Decimal


@dataclass(frozen=True)
class BreakEvenResult:
    fixed_costs: Decimal
    unit_price: Decimal
    unit_variable_cost: Decimal
    unit_contribution_margin: Decimal
    contribution_margin_ratio_pct: Decimal
    breakeven_units: Decimal
    breakeven_revenue: Decimal


def margin_and_markup(revenue: NumberLike, cost: NumberLike) -> MarginMarkupResult:
    """Compute exact gross profit, gross margin %, and markup %."""
    rev = _q2(_d(revenue))
    c = _q2(_d(cost))
    if rev <= 0 or c <= 0:
        raise ValueError("revenue and cost must be positive")
    gp = _q2(rev - c)
    margin = _q2((gp / rev) * Decimal("100"))
    markup = _q2((gp / c) * Decimal("100"))
    return MarginMarkupResult(rev, c, gp, margin, markup)


def margin_to_markup(margin_pct: NumberLike) -> Decimal:
    """Convert Gross Margin (%) to Markup (%): M / (1 - M)."""
    m = _d(margin_pct) / Decimal("100")
    if m >= Decimal("1") or m <= Decimal("-1"):
        raise ValueError("margin_pct must be strictly below 100%")
    return _q2((m / (Decimal("1") - m)) * Decimal("100"))


def markup_to_margin(markup_pct: NumberLike) -> Decimal:
    """Convert Markup (%) to Gross Margin (%): K / (1 + K)."""
    k = _d(markup_pct) / Decimal("100")
    if k <= Decimal("-1"):
        raise ValueError("markup_pct must be > -100%")
    return _q2((k / (Decimal("1") + k)) * Decimal("100"))


def break_even_analysis(
    fixed_costs: NumberLike,
    unit_price: NumberLike,
    unit_variable_cost: NumberLike,
) -> BreakEvenResult:
    """Compute break-even units and break-even revenue from unit economics."""
    fc = _q2(_d(fixed_costs))
    p = _q2(_d(unit_price))
    vc = _q2(_d(unit_variable_cost))
    cm = _q2(p - vc)
    if cm <= Decimal("0.00"):
        raise ValueError("unit_price must exceed unit_variable_cost")
    cm_ratio = _q2((cm / p) * Decimal("100"))
    be_units = (fc / cm).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    be_rev = _q2(fc / (cm / p))
    return BreakEvenResult(fc, p, vc, cm, cm_ratio, be_units, be_rev)


def operating_leverage(
    units_sold: NumberLike,
    unit_price: NumberLike,
    unit_variable_cost: NumberLike,
    fixed_costs: NumberLike,
) -> Decimal:
    """Degree of Operating Leverage (DOL) = Contribution Margin / Operating Income (EBIT)."""
    q = _d(units_sold)
    cm_total = q * (_d(unit_price) - _d(unit_variable_cost))
    ebit = cm_total - _d(fixed_costs)
    if ebit == Decimal("0"):
        raise ValueError("EBIT is zero; DOL is undefined at exact break-even")
    return _q2(cm_total / ebit)
