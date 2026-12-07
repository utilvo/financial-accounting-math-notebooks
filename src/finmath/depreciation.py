"""
Book Depreciation (IFRS IAS 16 / US GAAP) vs. Tax Depreciation (IRS Pub 946 MACRS)
and Deferred Tax Liability (ASC 740) timing differences.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import Dict, List, Union

getcontext().prec = 28

NumberLike = Union[int, float, str, Decimal]
CENT = Decimal("0.01")

# Official IRS Publication 946, Table A-1: MACRS GDS Half-Year Convention percentages
MACRS_GDS_HY_TABLES: Dict[int, List[Decimal]] = {
    3: [Decimal("33.33"), Decimal("44.45"), Decimal("14.81"), Decimal("7.41")],
    5: [
        Decimal("20.00"),
        Decimal("32.00"),
        Decimal("19.20"),
        Decimal("11.52"),
        Decimal("11.52"),
        Decimal("5.76"),
    ],
    7: [
        Decimal("14.29"),
        Decimal("24.49"),
        Decimal("17.49"),
        Decimal("12.49"),
        Decimal("8.93"),
        Decimal("8.92"),
        Decimal("8.93"),
        Decimal("4.46"),
    ],
    10: [
        Decimal("10.00"),
        Decimal("18.00"),
        Decimal("14.40"),
        Decimal("11.52"),
        Decimal("9.22"),
        Decimal("7.37"),
        Decimal("6.55"),
        Decimal("6.55"),
        Decimal("6.56"),
        Decimal("6.55"),
        Decimal("3.28"),
    ],
}


def _d(value: NumberLike) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _q2(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class DepreciationRow:
    year: int
    beginning_book_value: Decimal
    depreciation_expense: Decimal
    accumulated_depreciation: Decimal
    ending_book_value: Decimal
    method_note: str


@dataclass(frozen=True)
class DeferredTaxRow:
    year: int
    book_expense: Decimal
    tax_expense: Decimal
    temporary_difference: Decimal
    cumulative_difference: Decimal
    deferred_tax_liability: Decimal


def straight_line(
    cost: NumberLike,
    salvage: NumberLike,
    useful_life_years: int,
) -> List[DepreciationRow]:
    """IFRS IAS 16 / US GAAP Straight-Line depreciation with final-year cent reconciliation."""
    c = _q2(_d(cost))
    s = _q2(_d(salvage))
    n = int(useful_life_years)
    if c <= 0 or s < 0 or s > c or n <= 0:
        raise ValueError("Invalid cost, salvage, or useful_life_years")

    depreciable = c - s
    annual = _q2(depreciable / Decimal(n))
    rows: List[DepreciationRow] = []
    book = c
    accum = Decimal("0.00")

    for yr in range(1, n + 1):
        exp = (book - s) if yr == n else annual
        accum = _q2(accum + exp)
        end_book = _q2(book - exp)
        rows.append(DepreciationRow(yr, book, _q2(exp), accum, end_book, "Straight-Line"))
        book = end_book
    return rows


def double_declining_balance(
    cost: NumberLike,
    salvage: NumberLike,
    useful_life_years: int,
    switch_to_straight_line: bool = True,
) -> List[DepreciationRow]:
    """
    Double-Declining Balance (200% DB) with salvage floor and optional automatic
    optimal switch to Straight-Line (standard CPA / GAAP practice).
    """
    c = _q2(_d(cost))
    s = _q2(_d(salvage))
    n = int(useful_life_years)
    if c <= 0 or s < 0 or s > c or n <= 0:
        raise ValueError("Invalid cost, salvage, or useful_life_years")

    rate = Decimal("2") / Decimal(n)
    rows: List[DepreciationRow] = []
    book = c
    accum = Decimal("0.00")
    switched = False

    for yr in range(1, n + 1):
        remaining_years = n - yr + 1
        max_allowed = max(Decimal("0.00"), book - s)
        ddb_exp = _q2(book * rate)
        sl_exp = _q2(max_allowed / Decimal(remaining_years))

        if switch_to_straight_line and (switched or sl_exp >= ddb_exp):
            switched = True
            exp = max_allowed if remaining_years == 1 else sl_exp
            note = "Switched to Straight-Line"
        else:
            exp = min(ddb_exp, max_allowed)
            note = "200% DDB"

        accum = _q2(accum + exp)
        end_book = _q2(book - exp)
        rows.append(DepreciationRow(yr, book, _q2(exp), accum, end_book, note))
        book = end_book
    return rows


def sum_of_years_digits(
    cost: NumberLike,
    salvage: NumberLike,
    useful_life_years: int,
) -> List[DepreciationRow]:
    """Sum-of-the-Years'-Digits (SYD) accelerated book depreciation."""
    c = _q2(_d(cost))
    s = _q2(_d(salvage))
    n = int(useful_life_years)
    if c <= 0 or s < 0 or s > c or n <= 0:
        raise ValueError("Invalid cost, salvage, or useful_life_years")

    depreciable = c - s
    syd = Decimal(n * (n + 1) // 2)
    rows: List[DepreciationRow] = []
    book = c
    accum = Decimal("0.00")

    for yr in range(1, n + 1):
        remaining = n - yr + 1
        exp = (book - s) if yr == n else _q2(depreciable * Decimal(remaining) / syd)
        accum = _q2(accum + exp)
        end_book = _q2(book - exp)
        rows.append(DepreciationRow(yr, book, _q2(exp), accum, end_book, f"SYD ({remaining}/{syd})"))
        book = end_book
    return rows


def macrs_gds(
    unadjusted_basis: NumberLike,
    recovery_period_years: int = 5,
) -> List[DepreciationRow]:
    """
    IRS Publication 946 MACRS GDS (Half-Year Convention) Tax Depreciation.

    Under IRC Sec. 168 / IRS Pub 946, salvage value is statutorily $0 and the
    unadjusted basis is recovered 100% over (recovery_period + 1) tax years.
    """
    if recovery_period_years not in MACRS_GDS_HY_TABLES:
        raise ValueError(f"Unsupported MACRS class: {recovery_period_years}. Supported: {sorted(MACRS_GDS_HY_TABLES)}")

    basis = _q2(_d(unadjusted_basis))
    if basis <= 0:
        raise ValueError("unadjusted_basis must be positive")

    pcts = MACRS_GDS_HY_TABLES[recovery_period_years]
    rows: List[DepreciationRow] = []
    book = basis
    accum = Decimal("0.00")

    for idx, pct in enumerate(pcts, start=1):
        exp = book if idx == len(pcts) else _q2(basis * pct / Decimal("100"))
        accum = _q2(accum + exp)
        end_book = _q2(book - exp)
        rows.append(
            DepreciationRow(
                year=idx,
                beginning_book_value=book,
                depreciation_expense=_q2(exp),
                accumulated_depreciation=accum,
                ending_book_value=end_book,
                method_note=f"MACRS {recovery_period_years}-yr GDS ({pct}%)",
            )
        )
        book = end_book
    return rows


def book_vs_tax_deferred_tax(
    cost: NumberLike,
    book_salvage: NumberLike,
    useful_life_years: int = 5,
    tax_rate: NumberLike = Decimal("0.21"),
) -> List[DeferredTaxRow]:
    """
    Compare IFRS/GAAP Straight-Line book depreciation (with salvage) against
    IRS Pub 946 MACRS GDS tax depreciation ($0 statutory salvage) to compute
    ASC 740 temporary differences and Deferred Tax Liability (DTL) balances.
    """
    book_rows = straight_line(cost, book_salvage, useful_life_years)
    tax_rows = macrs_gds(cost, useful_life_years)
    rate = _d(tax_rate)
    horizon = max(len(book_rows), len(tax_rows))

    result: List[DeferredTaxRow] = []
    cum_diff = Decimal("0.00")
    for yr in range(1, horizon + 1):
        b_exp = book_rows[yr - 1].depreciation_expense if yr <= len(book_rows) else Decimal("0.00")
        t_exp = tax_rows[yr - 1].depreciation_expense if yr <= len(tax_rows) else Decimal("0.00")
        temp_diff = _q2(t_exp - b_exp)
        cum_diff = _q2(cum_diff + temp_diff)
        dtl = _q2(cum_diff * rate)
        result.append(DeferredTaxRow(yr, b_exp, t_exp, temp_diff, cum_diff, dtl))
    return result
