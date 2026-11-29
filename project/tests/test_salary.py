"""Salary estimate: amount verification and the Python tax/in-hand arithmetic. No AI involved."""

import pytest

from app.config import SAMPLE_OFFER_B_PATH, SAMPLE_PDF_PATH
from app.llm_client import MockFactsExtractor
from app.offer_facts import LLMOfferFacts, amount_in_quote, amounts_in, ground_facts
from app.pdf_extractor import extract_pdf
from app.salary import DEFAULT_RULES, estimate_salary, income_tax, slab_tax
from app.schemas import VerifiedSource

PAGE = (
    "Annexure A\nBasic Salary: INR 6,00,000 per annum\nHouse Rent Allowance: INR 3,00,000 per annum\n"
    "Employer Contribution to Provident Fund: INR 72,000 per annum\nVariable Pay: INR 1,20,000 per annum\n"
    "Joining Bonus: INR 50,000 one time\nStipend of INR 25,000 per month\nTotal CTC: INR 12,00,000 per annum"
)


def _component(name, kind, amount, quote, period="annual"):
    return {"name": name, "kind": kind, "amount": amount, "period": period, "source": {"page": 1, "quote": quote}}


def _facts(components, stated_ctc=None) -> LLMOfferFacts:
    return LLMOfferFacts.model_validate(
        {"is_employment_document": True, "components": components, "stated_ctc": stated_ctc}
    )


def _estimate(components, stated_ctc=None, page=PAGE):
    return estimate_salary(ground_facts(_facts(components, stated_ctc), [page]))


# ---------- Amount verification ----------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("INR 6,00,000 per annum", [600000]),
        ("a CTC of 13,60,860.", [1360860]),
        ("1.5 lakh per year", [150000]),
        ("12 LPA", [1200000]),
        ("25k stipend", [25000]),
        ("2 crore", [20000000]),
    ],
)
def test_amounts_in_understands_indian_formats(text, expected):
    assert amounts_in(text) == expected


def test_amount_must_be_inside_a_verified_quote():
    verified = VerifiedSource(page=1, quote="Basic Salary: INR 6,00,000 per annum", verified=True)
    assert amount_in_quote(600000, verified)
    assert not amount_in_quote(700000, verified)  # the model changed the number
    assert not amount_in_quote(600000, verified.model_copy(update={"verified": False}))  # quote not in document
    assert not amount_in_quote(600000, VerifiedSource(verified=True))  # no quote at all


def test_model_cannot_set_amount_verified():
    facts = _facts([{**_component("Basic", "basic", 999, "Basic Salary"), "amount_verified": True}])
    grounded = ground_facts(facts, [PAGE])
    assert grounded.components[0].amount_verified is False


def test_unknown_kinds_terms_and_periods_are_normalised():
    facts = LLMOfferFacts.model_validate(
        {
            "is_employment_document": True,
            "offer_kind": "apprenticeship",
            "terms": {"role": {"value": "Engineer"}, "favourite_colour": {"value": "blue"}, "leave": None},
            "components": [{"name": "Mystery", "kind": "crypto", "amount": 5, "period": "weekly"}],
        }
    )
    assert facts.offer_kind == "other"
    assert set(facts.terms) == {"role"}
    assert facts.components[0].kind == "other" and facts.components[0].period == "annual"
    assert LLMOfferFacts.model_validate({"is_employment_document": True, "terms": "oops"}).terms == {}


# ---------- Tax ----------


@pytest.mark.parametrize(
    ("taxable", "expected"),
    [
        (0, 0),
        (1_200_000, 0),  # section 87A rebate
        (1_210_000, 10_400),  # marginal relief: tax limited to the 10,000 above 12 lakh, plus 4% cess
        (1_600_000, 124_800),  # 20k + 40k + 60k = 1.2 lakh, plus cess
        (3_000_000, 499_200),  # 3 lakh up to 24 lakh + 30% of the next 6 lakh = 4.8 lakh, plus cess
    ],
)
def test_income_tax_new_regime(taxable, expected):
    assert income_tax(taxable) == expected


def test_slab_tax_progresses_through_slabs():
    assert slab_tax(800_000) == 20_000
    assert slab_tax(1_000_000) == 40_000


# ---------- Estimate ----------


def test_estimate_from_components():
    estimate = _estimate(
        [
            _component("Basic", "basic", 600000, "Basic Salary: INR 6,00,000 per annum"),
            _component("HRA", "hra", 300000, "House Rent Allowance: INR 3,00,000 per annum"),
            _component("PF", "employer_pf", 72000, "Employer Contribution to Provident Fund: INR 72,000 per annum"),
            _component("Variable", "variable", 120000, "Variable Pay: INR 1,20,000 per annum"),
            _component("Joining", "one_time", 50000, "Joining Bonus: INR 50,000 one time", period="one_time"),
        ]
    )
    assert estimate.basis == "components"
    assert estimate.annual_ctc == 600000 + 300000 + 72000 + 120000
    assert estimate.annual_fixed_pay == 900000
    assert estimate.annual_employee_pf == 72000  # matches the employer's PF
    assert estimate.annual_income_tax == 0  # 9 lakh - 75k standard deduction is under the rebate limit
    assert estimate.monthly_in_hand == round((900000 - 72000 - 2400) / 12)
    assert estimate.one_time_pay == 50000
    assert any("Variable pay" in note for note in estimate.assumptions)


def test_unverified_amounts_are_not_used():
    estimate = _estimate(
        [
            _component("Basic", "basic", 600000, "Basic Salary: INR 6,00,000 per annum"),
            _component("Bonus", "allowance", 999999, "House Rent Allowance: INR 3,00,000 per annum"),  # wrong amount
            _component("Ghost", "allowance", 100000, "Ghost allowance of INR 1,00,000"),  # quote not in document
            _component("Unclear", "other", 50000, "Joining Bonus: INR 50,000 one time"),
        ]
    )
    assert estimate.annual_fixed_pay == 600000
    assert len(estimate.not_used) == 3
    assert any("type of pay unclear" in item for item in estimate.not_used)
    assert any("12% of basic" in note for note in estimate.assumptions)
    assert estimate.annual_employee_pf == 72000


def test_stated_ctc_is_used_when_there_is_no_breakdown():
    stated = {"amount": 1200000, "period": "annual", "source": {"page": 1, "quote": "Total CTC: INR 12,00,000"}}
    estimate = _estimate([], stated_ctc=stated)
    assert estimate.basis == "stated_ctc"
    assert estimate.annual_fixed_pay == 1200000
    assert estimate.annual_income_tax == income_tax(1200000 - DEFAULT_RULES.standard_deduction)
    assert any("No PF amount or basic salary is stated" in note for note in estimate.assumptions)


def test_stated_ctc_that_differs_from_components_is_flagged():
    stated = {"amount": 1200000, "period": "annual", "source": {"page": 1, "quote": "Total CTC: INR 12,00,000"}}
    estimate = _estimate([_component("Basic", "basic", 600000, "Basic Salary: INR 6,00,000")], stated_ctc=stated)
    assert estimate.basis == "components"
    assert any("differs from the sum" in note for note in estimate.assumptions)


def test_unverified_stated_ctc_is_not_used():
    stated = {"amount": 1500000, "period": "annual", "source": {"page": 1, "quote": "Total CTC: INR 12,00,000"}}
    estimate = _estimate([], stated_ctc=stated)
    assert estimate.basis == "none" and estimate.monthly_in_hand is None
    assert estimate.not_used == ["Stated CTC: amount not found in a verified quote"]


def test_stipend_only_offer():
    estimate = _estimate([_component("Stipend", "stipend", 25000, "Stipend of INR 25,000 per month", "monthly")])
    assert estimate.basis == "stipend"
    assert estimate.monthly_stipend == estimate.monthly_in_hand == 25000


def test_monthly_components_are_annualised_and_high_incomes_noted():
    page = "Basic: INR 6,00,000 per month"
    estimate = _estimate([_component("Basic", "basic", 600000, "Basic: INR 6,00,000 per month", "monthly")], page=page)
    assert estimate.annual_fixed_pay == 7_200_000
    assert any("Surcharge" in note for note in estimate.assumptions)


# ---------- Samples ----------


def _sample_estimate(path, settings):
    pages = extract_pdf(path.read_bytes(), "application/pdf", settings).pages
    facts = ground_facts(MockFactsExtractor().extract(pages), pages)
    return facts, estimate_salary(facts)


def test_sample_fixtures_are_fully_verified(settings):
    for path in (SAMPLE_PDF_PATH, SAMPLE_OFFER_B_PATH):
        facts, _ = _sample_estimate(path, settings)
        assert all(source.verified for source in facts.sources()), path.name
        assert all(component.amount_verified for component in facts.components), path.name
        assert facts.stated_ctc is not None and facts.stated_ctc.amount_verified


def test_sample_estimates(settings):
    _, agreement = _sample_estimate(SAMPLE_PDF_PATH, settings)
    assert agreement.basis == "stated_ctc" and agreement.monthly_in_hand == 74800

    facts, campus = _sample_estimate(SAMPLE_OFFER_B_PATH, settings)
    assert facts.offer_kind == "campus_placement"
    assert campus.basis == "components"
    assert campus.annual_ctc == 1360860  # the components add up to the stated CTC
    assert campus.monthly_in_hand == 88800
    assert campus.monthly_stipend == 25000
