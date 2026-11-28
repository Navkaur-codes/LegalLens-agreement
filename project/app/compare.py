"""Side-by-side comparison of two offers. Built in Python from each offer's verified facts and estimate.

The comparison shows *differences* only. It never says which offer is better: that depends on the person.
"""

from typing import Literal

from pydantic import BaseModel

from app.offer_facts import TERM_LABELS, VerifiedOfferFacts
from app.salary import SalaryEstimate, SalaryResponse
from app.schemas import DISCLAIMER, VERIFICATION_NOTE, VerifiedSource

COMPARE_NOTE = (
    "This comparison shows what each document states, side by side. It does not say which offer is better; "
    "that depends on your own priorities."
)

OFFER_KIND_LABELS = {
    "employment": "Employment offer / agreement",
    "internship": "Internship offer",
    "campus_placement": "Campus placement offer",
    "other": "Other",
}

# (label, field of SalaryEstimate); amounts are compared after the per-offer estimate is calculated.
MONEY_ROWS: list[tuple[str, str]] = [
    ("Annual CTC", "annual_ctc"),
    ("Fixed pay (per year)", "annual_fixed_pay"),
    ("Variable pay (per year)", "annual_variable_pay"),
    ("One-time payments", "one_time_pay"),
    ("Monthly stipend", "monthly_stipend"),
    ("Estimated monthly in-hand", "monthly_in_hand"),
]


class CompareCell(BaseModel):
    value: str | None = None
    source: VerifiedSource | None = None


class CompareRow(BaseModel):
    key: str
    label: str
    group: Literal["offer", "money", "terms"]
    a: CompareCell
    b: CompareCell
    differs: bool


class ComparisonResponse(BaseModel):
    offer_a: SalaryResponse
    offer_b: SalaryResponse
    rows: list[CompareRow]
    is_demo: bool = False
    is_mock: bool = False
    compare_note: str = COMPARE_NOTE
    verification_note: str = VERIFICATION_NOTE
    disclaimer: str = DISCLAIMER


def format_inr(amount: float | None) -> str | None:
    """Indian digit grouping: 1360860 → "₹13,60,860"."""
    if amount is None:
        return None
    digits = str(round(amount))
    last3, rest = digits[-3:], digits[:-3]
    groups = []
    while rest:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    return "₹" + ",".join([*groups, last3])


def _same(a: str | None, b: str | None) -> bool:
    def norm(value: str | None) -> str:
        return " ".join((value or "").lower().split())

    return norm(a) == norm(b)


def _row(key: str, label: str, group: str, a: CompareCell, b: CompareCell) -> CompareRow:
    return CompareRow(key=key, label=label, group=group, a=a, b=b, differs=not _same(a.value, b.value))


def _money(estimate: SalaryEstimate, field: str) -> CompareCell:
    value = getattr(estimate, field)
    # Zero means "none found" for the optional extras; show it as not stated rather than "₹0".
    return CompareCell(value=format_inr(value) if value else None)


def _term(facts: VerifiedOfferFacts, key: str) -> CompareCell:
    fact = facts.terms.get(key)
    if fact is None or not fact.value:
        return CompareCell()
    return CompareCell(value=fact.value, source=fact.source)


def comparison_rows(a: SalaryResponse, b: SalaryResponse) -> list[CompareRow]:
    rows = [
        _row("employer", "Employer", "offer", CompareCell(value=a.facts.employer), CompareCell(value=b.facts.employer)),
        _row(
            "offer_kind",
            "Type of offer",
            "offer",
            CompareCell(value=OFFER_KIND_LABELS[a.facts.offer_kind]),
            CompareCell(value=OFFER_KIND_LABELS[b.facts.offer_kind]),
        ),
    ]
    rows += [
        _row(field, label, "money", _money(a.estimate, field), _money(b.estimate, field)) for label, field in MONEY_ROWS
    ]
    rows += [_row(key, label, "terms", _term(a.facts, key), _term(b.facts, key)) for key, label in TERM_LABELS.items()]
    # Hide rows that neither document states, so the table stays readable.
    return [row for row in rows if row.a.value or row.b.value]


def build_comparison(a: SalaryResponse, b: SalaryResponse, *, is_demo: bool = False) -> ComparisonResponse:
    return ComparisonResponse(
        offer_a=a,
        offer_b=b,
        rows=comparison_rows(a, b),
        is_demo=is_demo,
        is_mock=a.is_mock or b.is_mock,
    )
