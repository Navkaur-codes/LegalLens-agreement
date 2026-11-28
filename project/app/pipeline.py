"""Pipelines shared by the API and scripts. Each one: AI step → check → ground → (calculate) → respond."""

from app.chat import ChatResponse, chunk_pages, ground_answer, retrieve
from app.compare import ComparisonResponse, build_comparison
from app.errors import UnsupportedDocumentError
from app.grounding import ground_brief
from app.llm_client import BriefGenerator, ChatAnswerer, FactsExtractor
from app.offer_facts import ground_facts
from app.pdf_extractor import ExtractedDocument
from app.salary import SalaryResponse, estimate_salary
from app.schemas import BriefResponse, DocumentMeta

NOT_EMPLOYMENT_MESSAGE = (
    "This does not look like an employment document. LegalLens supports offer letters, internship offers, "
    "campus placement offers and employment agreements."
)


def _meta(document: ExtractedDocument, filename: str) -> DocumentMeta:
    return DocumentMeta(filename=filename, pages=document.page_count, characters=document.char_count)


def build_brief(
    document: ExtractedDocument, filename: str, generator: BriefGenerator, *, is_demo: bool = False
) -> BriefResponse:
    llm_brief = generator.generate(document.pages)
    if not llm_brief.is_employment_document:
        raise UnsupportedDocumentError(NOT_EMPLOYMENT_MESSAGE)

    grounded = ground_brief(llm_brief, document.pages)
    meta = _meta(document, filename)
    return BriefResponse(
        **grounded.model_dump(),
        document=meta,
        is_demo=is_demo,
        is_mock=generator.is_mock,
        page_texts=document.pages,
    )


def build_salary_report(
    document: ExtractedDocument, filename: str, extractor: FactsExtractor, *, is_demo: bool = False
) -> SalaryResponse:
    """AI extracts the facts, the server verifies quotes and amounts, then Python calculates the estimate."""
    facts = extractor.extract(document.pages)
    if not facts.is_employment_document:
        raise UnsupportedDocumentError(f"{filename}: {NOT_EMPLOYMENT_MESSAGE}")
    verified = ground_facts(facts, document.pages)
    return SalaryResponse(
        document=_meta(document, filename),
        facts=verified,
        estimate=estimate_salary(verified),
        is_demo=is_demo,
        is_mock=extractor.is_mock,
    )


def build_offer_comparison(
    first: tuple[ExtractedDocument, str],
    second: tuple[ExtractedDocument, str],
    extractor: FactsExtractor,
    *,
    is_demo: bool = False,
) -> ComparisonResponse:
    """One facts extraction per document (two AI calls in live mode), then a Python side-by-side table."""
    a = build_salary_report(*first, extractor, is_demo=is_demo)
    b = build_salary_report(*second, extractor, is_demo=is_demo)
    return build_comparison(a, b, is_demo=is_demo)


def answer_question(
    document: ExtractedDocument, question: str, answerer: ChatAnswerer, *, is_demo: bool = False
) -> ChatResponse:
    """Retrieve the most relevant chunks, ask the AI, then verify each cited quote against the whole document."""
    excerpts = retrieve(question, chunk_pages(document.pages))
    answer = answerer.answer(question, excerpts)
    citations = ground_answer(answer, document.pages)
    return ChatResponse(
        question=question,
        answer=answer.answer,
        found_in_document=answer.found_in_document,
        citations=citations,
        grounded=any(citation.verified for citation in citations),
        retrieved_pages=sorted({chunk.page for chunk in excerpts}),
        is_demo=is_demo,
        is_mock=answerer.is_mock,
    )
