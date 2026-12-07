# Quantitative Financial & Accounting Math — Reference Library, Notebooks & Golden Test Vectors

[![CI](https://github.com/utilvo/financial-accounting-math-notebooks/actions/workflows/ci.yml/badge.svg)](https://github.com/utilvo/financial-accounting-math-notebooks/actions/workflows/ci.yml)

A zero-dependency, exact-`Decimal` Python reference library, pre-executed Jupyter notebook suite, CLI tool, and golden regulatory test vector repository covering core financial and accounting mathematics:

- **Compound Interest & Disclosures:** Periodic / continuous compounding, mathematical Effective Annual Rate (`EAR`), and U.S. **CFPB Regulation DD** (`12 CFR Part 1030`, Appendix A) `APY` disclosure formulas.
- **Loan Amortization & Mortgage Points:** **CFPB Regulation Z** (`12 CFR Part 1026`, Appendix J) exact-penny level-payment schedules (`ending_balance == $0.00`), extra-payment acceleration, and **Mortgage Discount Points** evaluation comparing naive simple break-even against holding-horizon remaining-principal equity and **NPV** at opportunity cost of capital.
- **Book vs. Tax Depreciation & Deferred Taxes:** **IFRS IAS 16 / US GAAP** Straight-Line, Sum-of-the-Years'-Digits (SYD), and **200% Double-Declining Balance (DDB) with optimal Straight-Line switch** vs. **IRS Publication 946 MACRS GDS** (Half-Year Convention, Table A-1, `$0` statutory salvage) and **FASB ASC 740** Deferred Tax Liability (DTL) timing differences.
- **Unit Economics & Cost Accounting:** Gross Margin vs. Markup conversion identities, Break-Even Units & Revenue, and Degree of Operating Leverage (`DOL`).

---

## Why Exact `decimal.Decimal` Matters in Accounting Code

Standard IEEE-754 binary floating-point arithmetic (`float`) cannot represent base-10 cents exactly (e.g., `0.1 + 0.2 != 0.3`). Across a 360-month mortgage schedule or multi-year depreciation ledger, naive float rounding accumulates cent discrepancies that fail audit reconciliation.

Every routine in `src/finmath/` operates strictly on Python's `decimal.Decimal` (28-digit working precision, `ROUND_HALF_UP` to `$0.01`) with explicit final-period reconciliation so that:
- `sum(principal_payments) == original_loan_principal` and `final_ending_balance == Decimal("0.00")`.
- `book_accumulated_depreciation + salvage_value == asset_cost`.
- `macrs_accumulated_depreciation == unadjusted_tax_basis` (`100.00%` recovery, `$0.00` salvage).

---

## Core Formulas & Regulatory Standards

| Domain | Formula / Rule | Authoritative Reference |
| :--- | :--- | :--- |
| **Periodic Compounding** | $A = P\left(1 + \frac{r}{n}\right)^{nt}$ | [SEC Investor.gov](https://www.investor.gov/financial-tools-calculators/calculators/compound-interest-calculator) |
| **Mathematical EAR** | $\mathrm{EAR} = \left(1 + \frac{r}{n}\right)^n - 1$ | Standard Financial Mathematics |
| **U.S. Deposit APY** | $\mathrm{APY} = 100\left[\left(1 + \frac{I}{P}\right)^{365/\text{Days}} - 1\right]$ | [CFPB Reg DD (12 CFR Part 1030)](https://www.consumerfinance.gov/rules-policy/regulations/1030/) |
| **Level-Payment Amortization** | $\mathrm{PMT} = P \cdot \frac{r_m(1+r_m)^N}{(1+r_m)^N - 1}$ | [CFPB Reg Z, Appendix J](https://www.consumerfinance.gov/rules-policy/regulations/1026/j/) |
| **Book DDB → SL Switch** | Switch when $\frac{\text{Book} - \text{Salvage}}{\text{Remaining Years}} \ge \frac{2}{n}\cdot\text{Book}$ | [IFRS IAS 16](https://www.ifrs.org/issued-standards/list-of-standards/ias-16-property-plant-and-equipment/) / US GAAP |
| **Tax MACRS GDS (HY)** | Official Table A-1 percentages (`3, 5, 7, 10 yr`), `$0` salvage | [IRS Publication 946](https://www.irs.gov/publications/p946) |
| **Book-Tax Timing (DTL)** | $\text{DTL}_t = \text{TaxRate} \times \sum_{i=1}^{t}(\text{TaxDep}_i - \text{BookDep}_i)$ | [FASB ASC 740](https://asc.fasb.org/) |
| **Margin ↔ Markup** | $\text{Markup} = \frac{\text{Margin}}{1 - \text{Margin}}$, $\text{Margin} = \frac{\text{Markup}}{1 + \text{Markup}}$ | Cost Accounting / [SBA Cost Planning](https://www.sba.gov/business-guide/plan-your-business/calculate-your-startup-costs) |

---

## Repository Structure

```text
financial-accounting-math-notebooks/
├── .github/workflows/ci.yml                                      # Python 3.10 / 3.11 / 3.12 automated verification CI
├── src/finmath/
│   ├── interest.py                                               # Compound interest, EAR, CFPB Reg DD APY
│   ├── amortization.py                                           # CFPB Reg Z exact-penny schedules & Mortgage Points NPV
│   ├── depreciation.py                                           # IAS 16 SL/DDB-switch/SYD, IRS Pub 946 MACRS, ASC 740 DTL
│   ├── margins.py                                                # Margin/Markup, Break-Even, Degree of Operating Leverage
│   └── cli.py                                                    # Zero-dependency JSON CLI & golden vector verifier
├── notebooks/
│   ├── 01_compound_interest_ear_vs_reg_dd_apy.ipynb              # Executed notebook: EAR vs Reg DD APY comparison
│   ├── 02_mortgage_amortization_and_discount_points_npv.ipynb    # Executed notebook: $385K duplex points break-even vs NPV
│   ├── 03_depreciation_ias16_ddb_switch_vs_irs_macrs_asc740.ipynb # Executed notebook: Book vs Tax MACRS & ASC 740 DTL
│   └── 04_margin_markup_breakeven_and_operating_leverage.ipynb   # Executed notebook: Margin/Markup & DOL sensitivity
├── financial_accounting_calculations_guide.ipynb                 # Consolidated all-in-one walkthrough notebook
├── benchmarks/golden_vectors.json                                # Machine-readable regulatory verification vectors
├── tests/test_finmath.py                                         # 20 automated unit & golden-vector tests
├── pyproject.toml
└── LICENSE                                                       # MIT License
```

---

## Quick Start (Python 3.10+, Zero External Dependencies)

### 1. Run the automated verification suite

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m finmath verify-vectors
```

### 2. Use the CLI directly

```bash
# Exact-penny 30-year mortgage schedule summary ($308,000 @ 6.75%)
PYTHONPATH=src python -m finmath amortize --principal 308000 --rate 0.0675 --months 360

# Compare 1.5 mortgage discount points (6.75% vs 6.375%) over a 5-year holding horizon
PYTHONPATH=src python -m finmath points --loan 308000 --rate-a 0.0675 --rate-b 0.06375 --points 1.5 --hold-months 60 --opp-rate 0.045

# Book 200% DDB with automatic Straight-Line switch ($25,000 cost, $2,500 salvage, 5 yr)
PYTHONPATH=src python -m finmath depreciate --cost 25000 --salvage 2500 --life 5 --method ddb

# IRS Pub 946 5-year MACRS GDS tax schedule ($25,000 basis, $0 statutory salvage)
PYTHONPATH=src python -m finmath depreciate --cost 25000 --life 5 --method macrs

# ASC 740 Book-vs-Tax Deferred Tax Liability schedule
PYTHONPATH=src python -m finmath depreciate --cost 25000 --salvage 2500 --life 5 --method dtl
```

### 3. Import in Python

```python
from finmath import mortgage_points_analysis, double_declining_balance, macrs_gds

pts = mortgage_points_analysis(
    loan_amount="308000",
    rate_without_points="0.0675",
    rate_with_points="0.06375",
    points_percent="1.5",
    term_months=360,
    hold_months=60,
    opportunity_cost_annual="0.045",
)
print(pts.simple_breakeven_months, pts.ending_balance_diff, pts.npv_advantage_at_hold)
```

---

## Relationship to Utilvo

This repository serves as the open-source Python verification baseline and golden test-vector suite (`benchmarks/golden_vectors.json`) used to cross-check the client-side browser financial calculators maintained at [Utilvo Finance Calculators](https://utilvo.com/finance-calculators). All calculations, regulatory schedules, and unit tests run 100% locally with zero network calls.

## License

MIT License — see [`LICENSE`](./LICENSE).
