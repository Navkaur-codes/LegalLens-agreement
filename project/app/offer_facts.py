"""Offer facts: the key terms and pay figures of one offer, used by the salary estimate and the comparison.

The AI only *extracts* facts (with a cited quote for each). The server then:
1. verifies every quote against the document (same grounding as the brief), and
2. checks that each extracted amount really appears inside its verified quote (`amount_verified`).
Only amounts that pass both checks are used in any calculation.
"""

import re
from typing import Any, Literal, get_args

from pydantic import BaseModel, Field, field_validator

from app.grounding import normalize_pages, verify_source
from app.schemas import CitedSource, OfferKind, VerifiedSource, _choice_or_other

ComponentKind = Literal[
    "basic",  # basic salary
    "hra",  # house rent allowance
    "allowance",  # special / other monthly allowances
    "other_fixed",  # any other fixed pay paid monthly
    "employer_pf",  # employer's provident fund contribution (part of CTC, not paid out monthly)
    "gratuity",
    "insurance",
    "variable",  # performance / variable pay, bonus at target
    "one_time",  # joining bonus, relocation, sign-on
    "stipend",  # internship stipend
    "other",
]
AmountPeriod = Literal["annual", "monthly", "one_time"]

# The comparable terms, in display order. Keys are what the model returns under "terms".
TERM_LABELS: dict[str, str] = {
    "role": "Role",
    "location": "Location",
    "start_date": "Joining date",
    "duration": "Internship / training duration",
    "probation": "Probation",
    "notice_period": "Notice period",
    "bond": "Service bond / training commitment",
    "non_compete": "Non-compete",
    "working_hours": "Working hours",
    "leave": "Paid leave",
}

_AMOUNT = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(lakhs?|lacs?|crores?|lpa|k)?\b", re.IGNORECASE)
_MULTIPLIERS = {"lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "lpa": 1e5, "crore": 1e7, "crores": 1e7, "k": 1e3}


# ---------- What the model returns ----------


class CitedFact(BaseModel):
    value: str | None = None
    source: CitedSource = Field(default_factory=CitedSource)


class _ComponentInfo(BaseModel):
    name: str
    kind: ComponentKind = "other"

    @field_validator("kind", mode="before")
    @classmethod
    def _kind(cls, value: Any) -> Any:
        return _choice_or_other(value, get_args(ComponentKind))


class _Money(BaseModel):
    amount: float = Field(ge=0)
    period: AmountPeriod = "annual"

    @field_validator("period", mode="before")
    @classmethod
    def _period(cls, value: Any) -> Any:
        return value if value in get_args(AmountPeriod) else "annual"


class CitedMoney(_Money):
    source: CitedSource = Field(default_factory=CitedSource)


class CitedPayComponent(_ComponentInfo, CitedMoney):
    pass


class LLMOfferFacts(BaseModel):
    """Exactly what the facts extractor must return."""

    is_employment_document: bool
    offer_kind: OfferKind = "employment"
    employer: str | None = None
    terms: dict[str, CitedFact] = Field(default_factory=dict)
    stated_ctc: CitedMoney | None = None
    components: list[CitedPayComponent] = Field(default_factory=list)

    @field_validator("offer_kind", mode="before")
    @classmethod
    def _offer_kind(cls, value: Any) -> Any:
        return _choice_or_other(value, get_args(OfferKind))

    @field_validator("terms", mode="before")
    @classmethod
    def _known_terms_only(cls, value: Any) -> Any:
        """Drop keys we do not display, and empty values, instead of failing validation."""
        if not isinstance(value, dict):
            return {}
        return {key: item for key, item in value.items() if key in TERM_LABELS and item}


# ---------- After server-side verification ----------


class VerifiedFact(BaseModel):
    value: str | None = None
    source: VerifiedSource = Field(default_factory=VerifiedSource)


class VerifiedMoney(_Money):
    source: VerifiedSource
    amount_verified: bool = False  # set by the server: the amount appears in the verified quote


class VerifiedPayComponent(_ComponentInfo, VerifiedMoney):
    pass


class VerifiedOfferFacts(BaseModel):
    offer_kind: OfferKind = "employment"
    employer: str | None = None
    terms: dict[str, VerifiedFact] = Field(default_factory=dict)
    stated_ctc: VerifiedMoney | None = None
    components: list[VerifiedPayComponent] = Field(default_factory=list)

    def sources(self) -> list[VerifiedSource]:
        items = [fact.source for fact in self.terms.values()]
        items += [component.source for component in self.components]
        if self.stated_ctc:
            items.append(self.stated_ctc.source)
        return items


# ---------- Verification ----------


def amounts_in(text: str) -> list[float]:
    """Every money-like number in the text: "6,00,000" → 600000, "1.5 lakh" → 150000, "25k" → 25000."""
    values = []
    for digits, unit in _AMOUNT.findall(text):
        number = float(digits.replace(",", "").rstrip("."))
        values.append(number * _MULTIPLIERS.get(unit.lower(), 1))
    return values


def amount_in_quote(amount: float, source: VerifiedSource) -> bool:
    """True only if the quote is verified AND it contains this exact amount."""
    if not source.verified or not source.quote:
        return False
    return any(abs(value - amount) < 0.5 for value in amounts_in(source.quote))


def _verify_money(money: CitedMoney, pages: list[str]) -> dict[str, Any]:
    source = verify_source(money.source, pages)
    data = money.model_dump(exclude={"source"})
    return {**data, "source": source, "amount_verified": amount_in_quote(money.amount, source)}


def ground_facts(facts: LLMOfferFacts, pages: list[str]) -> VerifiedOfferFacts:
    """Verify every cited quote and every extracted amount against the document pages."""
    normalized = normalize_pages(pages)
    return VerifiedOfferFacts(
        offer_kind=facts.offer_kind,
        employer=facts.employer,
        terms={
            key: VerifiedFact(value=fact.value, source=verify_source(fact.source, normalized))
            for key, fact in facts.terms.items()
        },
        stated_ctc=_verify_money(facts.stated_ctc, normalized) if facts.stated_ctc else None,
        components=[_verify_money(component, normalized) for component in facts.components],
    )
