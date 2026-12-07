"""
Exact-penny Loan Amortization (CFPB Regulation Z, Appendix J) and
Mortgage Discount Points Break-Even / NPV Analysis.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import List, Union

getcontext().prec = 28

NumberLike = Union[int, float, str, Decimal]
CENT = Decimal("0.01")


def _d(value: NumberLike) -> Decimal:
    return value if isinstance(value, Decimal) else Decimal(str(value))


def _q2(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class AmortizationRow:
    period: int
    beginning_balance: Decimal
    scheduled_payment: Decimal
    extra_payment: Decimal
    interest: Decimal
    principal: Decimal
    ending_balance: Decimal


@dataclass(frozen=True)
class AmortizationSummary:
    principal: Decimal
    annual_rate: Decimal
    term_months: int
    monthly_payment: Decimal
    actual_months: int
    total_paid: Decimal
    total_interest: Decimal
    schedule: List[AmortizationRow]


@dataclass(frozen=True)
class PointsAnalysisResult:
    loan_amount: Decimal
    rate_without_points: Decimal
    rate_with_points: Decimal
    points_cost: Decimal
    payment_without_points: Decimal
    payment_with_points: Decimal
    monthly_savings: Decimal
    simple_breakeven_months: Decimal
    hold_months: int
    cumulative_payment_savings: Decimal
    cumulative_interest_savings: Decimal
    ending_balance_diff: Decimal
    net_nominal_advantage_at_hold: Decimal
    npv_advantage_at_hold: Decimal


def level_payment(
    principal: NumberLike,
    annual_rate: NumberLike,
    term_months: int,
) -> Decimal:
    """Compute exact monthly P&I payment rounded to cents via ROUND_HALF_UP."""
    p = _d(principal)
    r = _d(annual_rate) / Decimal("12")
    n = int(term_months)
    if p <= 0 or n <= 0:
        raise ValueError("principal and term_months must be positive")
    if r == 0:
        return _q2(p / Decimal(n))
    factor = (Decimal("1") + r) ** n
    pmt = p * (r * factor) / (factor - Decimal("1"))
    return _q2(pmt)


def amortization_schedule(
    principal: NumberLike,
    annual_rate: NumberLike,
    term_months: int,
    extra_monthly: NumberLike = 0,
) -> AmortizationSummary:
    """
    Generate an exact-penny level-payment amortization schedule.

    The final period automatically adjusts to clear any fractional-cent rounding
    residual so that sum(principal) == original principal and ending_balance == 0.00.
    """
    p = _q2(_d(principal))
    annual = _d(annual_rate)
    monthly_r = annual / Decimal("12")
    extra = _q2(_d(extra_monthly))
    pmt = level_payment(p, annual, term_months)

    bal = p
    rows: List[AmortizationRow] = []
    total_interest = Decimal("0.00")
    total_paid = Decimal("0.00")

    for m in range(1, term_months + 1):
        if bal <= Decimal("0.00"):
            break
        interest = _q2(bal * monthly_r)
        is_final = m == term_months
        if is_final:
            prin = bal
            actual_sched = prin + interest
            actual_extra = Decimal("0.00")
        else:
            sched_prin = pmt - interest
            if sched_prin < Decimal("0.00"):
                raise ValueError("Scheduled payment does not cover accrued interest (negative amortization)")
            if sched_prin >= bal:
                prin = bal
                actual_sched = prin + interest
                actual_extra = Decimal("0.00")
            else:
                remaining_after_sched = bal - sched_prin
                actual_extra = min(extra, remaining_after_sched)
                prin = sched_prin + actual_extra
                actual_sched = pmt

        end_bal = _q2(bal - prin)
        rows.append(
            AmortizationRow(
                period=m,
                beginning_balance=bal,
                scheduled_payment=_q2(actual_sched),
                extra_payment=_q2(actual_extra),
                interest=interest,
                principal=_q2(prin),
                ending_balance=end_bal,
            )
        )
        total_interest += interest
        total_paid += actual_sched + actual_extra
        bal = end_bal

    return AmortizationSummary(
        principal=p,
        annual_rate=annual,
        term_months=term_months,
        monthly_payment=pmt,
        actual_months=len(rows),
        total_paid=_q2(total_paid),
        total_interest=_q2(total_interest),
        schedule=rows,
    )


def mortgage_points_analysis(
    loan_amount: NumberLike,
    rate_without_points: NumberLike,
    rate_with_points: NumberLike,
    points_percent: NumberLike,
    term_months: int = 360,
    hold_months: int = 60,
    opportunity_cost_annual: NumberLike = Decimal("0.045"),
) -> PointsAnalysisResult:
    """
    Compare Scenario A (no points) vs Scenario B (paying discount points).

    Goes beyond naive simple break-even (points_cost / monthly_savings) by
    incorporating remaining principal balance difference at exit/refinance
    and Net Present Value (NPV) at the investor's opportunity cost of capital.
    """
    loan = _q2(_d(loan_amount))
    pts_cost = _q2(loan * (_d(points_percent) / Decimal("100")))
    sched_a = amortization_schedule(loan, rate_without_points, term_months)
    sched_b = amortization_schedule(loan, rate_with_points, term_months)

    monthly_savings = _q2(sched_a.monthly_payment - sched_b.monthly_payment)
    if monthly_savings <= Decimal("0.00"):
        raise ValueError("rate_with_points must yield positive monthly savings")

    simple_be = (pts_cost / monthly_savings).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

    h = min(int(hold_months), len(sched_a.schedule), len(sched_b.schedule))
    cum_pmt_savings = _q2(monthly_savings * Decimal(h))
    cum_int_a = sum((r.interest for r in sched_a.schedule[:h]), Decimal("0.00"))
    cum_int_b = sum((r.interest for r in sched_b.schedule[:h]), Decimal("0.00"))
    cum_int_savings = _q2(cum_int_a - cum_int_b)

    end_bal_a = sched_a.schedule[h - 1].ending_balance
    end_bal_b = sched_b.schedule[h - 1].ending_balance
    bal_diff = _q2(end_bal_a - end_bal_b)  # positive means Scenario B has lower remaining principal

    # Total nominal wealth advantage at exit = cumulative payment savings + lower payoff balance - upfront points
    net_nominal = _q2(cum_pmt_savings + bal_diff - pts_cost)

    # Discounted NPV at opportunity cost of capital
    disc_m = _d(opportunity_cost_annual) / Decimal("12")
    pv_savings = Decimal("0")
    for m in range(1, h + 1):
        pv_savings += monthly_savings / ((Decimal("1") + disc_m) ** m)
    pv_bal_diff = bal_diff / ((Decimal("1") + disc_m) ** h)
    npv = _q2(pv_savings + pv_bal_diff - pts_cost)

    return PointsAnalysisResult(
        loan_amount=loan,
        rate_without_points=_d(rate_without_points),
        rate_with_points=_d(rate_with_points),
        points_cost=pts_cost,
        payment_without_points=sched_a.monthly_payment,
        payment_with_points=sched_b.monthly_payment,
        monthly_savings=monthly_savings,
        simple_breakeven_months=simple_be,
        hold_months=h,
        cumulative_payment_savings=cum_pmt_savings,
        cumulative_interest_savings=cum_int_savings,
        ending_balance_diff=bal_diff,
        net_nominal_advantage_at_hold=net_nominal,
        npv_advantage_at_hold=npv,
    )
