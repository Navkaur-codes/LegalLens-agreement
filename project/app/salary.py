"""CTC → estimated monthly in-hand pay. Pure Python: the AI never does this arithmetic.

Only amounts the server has verified (quote found in the document AND the amount found in that quote)
are used. Everything else is listed as "not used" so the user can check it by hand.
"""

from dataclasses import dataclass

from pydantic import BaseModel, Field

from app.offer_facts import VerifiedMoney, VerifiedOfferFacts, VerifiedPayComponent
from app.schemas import DISCLAIMER, VERIFICATION_NOTE, DocumentMeta

FIXED_KINDS = {"basic", "hra", "allowance", "other_fixed"}
EMPLOYER_KINDS = {"employer_pf", "gratuity", "insurance"}

SALARY_NOTE = (
    "This is a rough estimate for planning, not tax or financial advice. Actual in-hand pay depends on your "
    "final salary structure, tax regime, declarations and deductions. Confirm the figures with HR."
)


@dataclass(frozen=True)
class TaxRules:
    """Income-tax assumptions. Update these if the slabs change; every number lives here."""

    name: str = "New tax regime, FY 2025-26 slabs"
    standard_deduction: float = 75_000
    # (upper limit of the slab, rate); the last slab has no upper limit.
    slabs: tuple[tuple[float, float], ...] = (
        (400_000, 0.00),
        (800_000, 0.05),
        (1_200_000, 0.10),
        (1_600_000, 0.15),
        (2_000_000, 0.20),
        (2_400_000, 0.25),
        (float("inf"), 0.30),
    )
    rebate_limit: float = 1_200_000  # section 87A: no tax up to this taxable income
    cess_rate: float = 0.04
    surcharge_threshold: float = 5_000_000  # surcharge above this is not modelled
    professional_tax: float = 2_400  # per year; varies by state
    employee_pf_rate: float = 0.12  # of basic salary


DEFAULT_RULES = TaxRules()


class SalaryEstimate(BaseModel):
    """All amounts in INR, rounded to whole rupees."""

    basis: str  # "components", "stated_ctc", "stipend" or "none"
    tax_rules: str
    annual_ctc: float | None = None
    annual_fixed_pay: float = 0
    annual_variable_pay: float = 0
    one_time_pay: float = 0
    annual_employer_contributions: float = 0
    annual_employee_pf: float = 0
    annual_professional_tax: float = 0
    annual_income_tax: float = 0
    monthly_gross: float | None = None
    monthly_in_hand: float | None = None
    monthly_stipend: float | None = None
    assumptions: list[str] = Field(default_factory=list)
    not_used: list[str] = Field(default_factory=list)


def annual_amount(money: VerifiedMoney) -> float:
    return money.amount * 12 if money.period == "monthly" else money.amount


def slab_tax(taxable: float, rules: TaxRules = DEFAULT_RULES) -> float:
    """Tax from the slabs alone (before rebate and cess)."""
    tax, lower = 0.0, 0.0
    for upper, rate in rules.slabs:
        if taxable > lower:
            tax += (min(taxable, upper) - lower) * rate
        lower = upper
    return tax


def income_tax(taxable: float, rules: TaxRules = DEFAULT_RULES) -> float:
    """Slab tax, then the section 87A rebate (with marginal relief), then health & education cess."""
    if taxable <= rules.rebate_limit:
        return 0
    # Marginal relief: just above the rebate limit, tax cannot exceed the income above that limit.
    tax = min(slab_tax(taxable, rules), taxable - rules.rebate_limit)
    return round(tax * (1 + rules.cess_rate))


def _inr(amount: float) -> str:
    return f"₹{amount:,.0f}"


def estimate_salary(facts: VerifiedOfferFacts, rules: TaxRules = DEFAULT_RULES) -> SalaryEstimate:
    used: list[VerifiedPayComponent] = []
    not_used: list[str] = []
    for component in facts.components:
        if not component.amount_verified:
            not_used.append(f"{component.name}: amount not found in a verified quote")
        elif component.kind == "other":
            not_used.append(f"{component.name}: type of pay unclear")
        else:
            used.append(component)

    def total(kinds: set[str]) -> float:
        return sum(annual_amount(c) for c in used if c.kind in kinds and c.period != "one_time")

    fixed = total(FIXED_KINDS)
    employer = total(EMPLOYER_KINDS)
    variable = total({"variable"})
    one_time = sum(c.amount for c in used if c.kind == "one_time" or c.period == "one_time")
    stipends = [c for c in used if c.kind == "stipend" and c.period != "one_time"]
    monthly_stipend = sum(c.amount if c.period == "monthly" else c.amount / 12 for c in stipends) or None
    basic = total({"basic"})
    assumptions: list[str] = []

    stated = facts.stated_ctc if facts.stated_ctc and facts.stated_ctc.amount_verified else None
    if facts.stated_ctc and not stated:
        not_used.append("Stated CTC: amount not found in a verified quote")

    if fixed > 0:
        basis = "components"
        annual_ctc = fixed + employer + variable
        if stated and abs(annual_amount(stated) - annual_ctc) >= 1:
            assumptions.append(
                f"The stated CTC ({_inr(annual_amount(stated))}) differs from the sum of the verified components "
                f"({_inr(annual_ctc)}). The estimate uses the components."
            )
    elif stated:
        basis = "stated_ctc"
        annual_ctc = annual_amount(stated)
        fixed = max(annual_ctc - employer - variable, 0)
        assumptions.append(
            "No salary breakdown was found, so the CTC (minus any verified variable pay or employer contributions) "
            "is treated as fixed monthly pay. If the CTC includes employer PF, gratuity or insurance, your actual "
            "in-hand pay will be lower."
        )
    elif monthly_stipend:
        assumptions.append("Stipend is shown before any tax deducted at source (TDS) by the company.")
        return SalaryEstimate(
            basis="stipend",
            tax_rules=rules.name,
            one_time_pay=round(one_time),
            monthly_stipend=round(monthly_stipend),
            monthly_in_hand=round(monthly_stipend),
            assumptions=assumptions,
            not_used=not_used,
        )
    else:
        return SalaryEstimate(
            basis="none",
            tax_rules=rules.name,
            assumptions=["No verified salary figures were found in the document, so no estimate is shown."],
            not_used=not_used,
        )

    # Employee PF: matches the employer's contribution when stated, else 12% of basic when basic is known.
    employer_pf = total({"employer_pf"})
    if employer_pf:
        employee_pf = employer_pf
        assumptions.append("Your PF contribution is assumed to equal the employer's PF contribution.")
    elif basic:
        employee_pf = basic * rules.employee_pf_rate
        assumptions.append(f"Your PF contribution is assumed at {rules.employee_pf_rate:.0%} of basic salary.")
    else:
        employee_pf = 0.0
        assumptions.append(
            "No PF amount or basic salary is stated, so PF is not deducted in this estimate. "
            "If PF is deducted, your in-hand pay will be lower."
        )

    professional_tax = rules.professional_tax
    assumptions.append(f"Professional tax is assumed at {_inr(professional_tax)} a year; it depends on your state.")

    taxable = max(fixed - rules.standard_deduction, 0)
    tax = income_tax(taxable, rules)
    assumptions.append(
        f"Income tax uses the {rules.name} with the {_inr(rules.standard_deduction)} standard deduction, the "
        "section 87A rebate and 4% cess, and no other deductions."
    )
    if variable or one_time:
        assumptions.append("Variable pay and one-time payments are not included in the monthly figure.")
    if taxable > rules.surcharge_threshold:
        assumptions.append("Surcharge for very high incomes is not included.")

    return SalaryEstimate(
        basis=basis,
        tax_rules=rules.name,
        annual_ctc=round(annual_ctc),
        annual_fixed_pay=round(fixed),
        annual_variable_pay=round(variable),
        one_time_pay=round(one_time),
        annual_employer_contributions=round(employer),
        annual_employee_pf=round(employee_pf),
        annual_professional_tax=round(professional_tax),
        annual_income_tax=tax,
        monthly_gross=round(fixed / 12),
        monthly_in_hand=round((fixed - employee_pf - professional_tax - tax) / 12),
        monthly_stipend=round(monthly_stipend) if monthly_stipend else None,
        assumptions=assumptions,
        not_used=not_used,
    )


class SalaryResponse(BaseModel):
    """The API response for POST /api/salary: the verified offer facts and the Python-calculated estimate."""

    document: DocumentMeta
    facts: VerifiedOfferFacts
    estimate: SalaryEstimate
    is_demo: bool = False
    is_mock: bool = False
    salary_note: str = SALARY_NOTE
    verification_note: str = VERIFICATION_NOTE
    disclaimer: str = DISCLAIMER
