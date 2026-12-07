"""Zero-dependency CLI for exact-Decimal financial & accounting verification."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from decimal import Decimal

from .amortization import amortization_schedule, mortgage_points_analysis
from .depreciation import (
    book_vs_tax_deferred_tax,
    double_declining_balance,
    macrs_gds,
    straight_line,
)
from .interest import compound_interest, reg_dd_apy
from .margins import break_even_analysis, margin_and_markup


def _json_default(obj):
    if isinstance(obj, Decimal):
        return str(obj)
    raise TypeError(f"Not JSON serializable: {type(obj)}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m finmath",
        description="Exact-Decimal financial & accounting calculation CLI (Reg Z, Reg DD, IAS 16, IRS Pub 946).",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_amort = sub.add_parser("amortize", help="Compute CFPB Reg Z exact-penny loan amortization summary")
    p_amort.add_argument("--principal", required=True)
    p_amort.add_argument("--rate", required=True, help="Annual rate as decimal, e.g. 0.0675")
    p_amort.add_argument("--months", type=int, default=360)
    p_amort.add_argument("--extra", default="0")

    p_pts = sub.add_parser("points", help="Compare mortgage discount points: simple break-even vs NPV")
    p_pts.add_argument("--loan", required=True)
    p_pts.add_argument("--rate-a", required=True, help="Rate without points, e.g. 0.0675")
    p_pts.add_argument("--rate-b", required=True, help="Rate with points, e.g. 0.06375")
    p_pts.add_argument("--points", required=True, help="Discount points %, e.g. 1.5")
    p_pts.add_argument("--months", type=int, default=360)
    p_pts.add_argument("--hold-months", type=int, default=60)
    p_pts.add_argument("--opp-rate", default="0.045")

    p_dep = sub.add_parser("depreciate", help="Compute IAS 16 SL / DDB-to-SL or IRS Pub 946 MACRS GDS schedule")
    p_dep.add_argument("--cost", required=True)
    p_dep.add_argument("--salvage", default="0")
    p_dep.add_argument("--life", type=int, default=5)
    p_dep.add_argument("--method", choices=["sl", "ddb", "macrs", "dtl"], default="ddb")

    p_ver = sub.add_parser("verify-vectors", help="Verify benchmarks/golden_vectors.json assertions")
    p_ver.add_argument(
        "--file",
        default=str(pathlib.Path(__file__).resolve().parents[2] / "benchmarks" / "golden_vectors.json"),
    )

    args = parser.parse_args(argv)

    if args.cmd == "amortize":
        res = amortization_schedule(args.principal, args.rate, args.months, args.extra)
        out = {
            "principal": res.principal,
            "annual_rate": res.annual_rate,
            "term_months": res.term_months,
            "actual_months": res.actual_months,
            "monthly_payment": res.monthly_payment,
            "total_paid": res.total_paid,
            "total_interest": res.total_interest,
            "final_ending_balance": res.schedule[-1].ending_balance,
        }
        print(json.dumps(out, indent=2, default=_json_default))
        return 0

    if args.cmd == "points":
        res = mortgage_points_analysis(
            args.loan,
            args.rate_a,
            args.rate_b,
            args.points,
            args.months,
            args.hold_months,
            args.opp_rate,
        )
        print(json.dumps(res.__dict__, indent=2, default=_json_default))
        return 0

    if args.cmd == "depreciate":
        if args.method == "sl":
            rows = straight_line(args.cost, args.salvage, args.life)
        elif args.method == "ddb":
            rows = double_declining_balance(args.cost, args.salvage, args.life, switch_to_straight_line=True)
        elif args.method == "macrs":
            rows = macrs_gds(args.cost, args.life)
        else:
            rows = book_vs_tax_deferred_tax(args.cost, args.salvage, args.life)
        print(json.dumps([r.__dict__ for r in rows], indent=2, default=_json_default))
        return 0

    if args.cmd == "verify-vectors":
        data = json.loads(pathlib.Path(args.file).read_text(encoding="utf-8"))
        # Run core vector checks
        c = compound_interest(**data["compound_interest"]["input"])
        assert str(c.ending_balance) == data["compound_interest"]["expected"]["ending_balance"]
        apy = reg_dd_apy(**data["reg_dd_apy"]["input"])
        assert str(apy) == data["reg_dd_apy"]["expected"]["apy_pct"]
        a = amortization_schedule(**data["amortization"]["input"])
        assert str(a.monthly_payment) == data["amortization"]["expected"]["monthly_payment"]
        assert str(a.schedule[-1].ending_balance) == "0.00"
        pts = mortgage_points_analysis(**data["mortgage_points_5yr"]["input"])
        assert str(pts.points_cost) == data["mortgage_points_5yr"]["expected"]["points_cost"]
        assert str(pts.simple_breakeven_months) == data["mortgage_points_5yr"]["expected"]["simple_breakeven_months"]
        m = margin_and_markup(**data["margin_markup"]["input"])
        assert str(m.gross_margin_pct) == data["margin_markup"]["expected"]["gross_margin_pct"]
        assert str(m.markup_pct) == data["margin_markup"]["expected"]["markup_pct"]
        be = break_even_analysis(**data["breakeven"]["input"])
        assert str(be.breakeven_units) == data["breakeven"]["expected"]["breakeven_units"]
        print(json.dumps({"status": "ALL_GOLDEN_VECTORS_VERIFIED", "vectors_checked": 6}, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
