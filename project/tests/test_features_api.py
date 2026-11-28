"""API tests for the salary, comparison and chat endpoints, and Swagger docs. Mock mode; no network."""

import pytest
from fastapi.testclient import TestClient

from app.compare import format_inr
from app.config import SAMPLE_OFFER_B_PATH, get_settings
from app.llm_client import get_chat_answerer, get_facts_extractor
from app.main import create_app
from app.middleware import DOCS_CSP, SECURITY_HEADERS
from app.offer_facts import LLMOfferFacts


class ExplodingAI:
    """Fails the test if any AI task is called."""

    is_mock = False

    def extract(self, pages):
        raise AssertionError("AI must not be called")

    def answer(self, question, excerpts):
        raise AssertionError("AI must not be called")


class NotEmploymentExtractor:
    is_mock = False

    def extract(self, pages):
        return LLMOfferFacts(is_employment_document=False)


@pytest.fixture
def campus_pdf() -> bytes:
    return SAMPLE_OFFER_B_PATH.read_bytes()


def _pdf(name: str, data: bytes):
    return (name, data, "application/pdf")


# ---------- Swagger ----------


def test_swagger_docs_are_served_with_their_own_csp(client):
    response = client.get("/docs")
    assert response.status_code == 200
    assert "swagger-ui" in response.text
    assert response.headers["Content-Security-Policy"] == DOCS_CSP


def test_the_rest_of_the_site_keeps_the_strict_csp(client):
    assert client.get("/").headers["Content-Security-Policy"] == SECURITY_HEADERS["Content-Security-Policy"]


def test_openapi_lists_every_feature(client):
    paths = client.get("/openapi.json").json()["paths"]
    for path in ("/api/brief", "/api/salary", "/api/compare", "/api/chat", "/api/compare/sample"):
        assert path in paths


def test_docs_can_be_disabled(settings):
    app = create_app(settings.model_copy(update={"enable_docs": False}))
    with TestClient(app) as test_client:
        assert test_client.get("/openapi.json").status_code == 404


# ---------- Salary ----------


def test_sample_salary_never_calls_the_ai(client):
    client.app.dependency_overrides[get_facts_extractor] = ExplodingAI
    body = client.post("/api/salary/sample").json()
    assert body["is_demo"] is True
    assert body["estimate"]["monthly_in_hand"] == 74800
    assert "not tax or financial advice" in body["salary_note"]


def test_salary_upload_in_mock_mode(client, campus_pdf):
    response = client.post("/api/salary", files={"file": _pdf("offer.pdf", campus_pdf)})
    assert response.status_code == 200
    body = response.json()
    assert body["is_mock"] is True and body["is_demo"] is False
    assert body["document"]["filename"] == "offer.pdf"
    assert body["facts"]["offer_kind"] == "campus_placement"
    assert body["estimate"]["basis"] == "components"


def test_salary_rejects_non_employment_documents(client, sample_pdf):
    client.app.dependency_overrides[get_facts_extractor] = NotEmploymentExtractor
    response = client.post("/api/salary", files={"file": _pdf("menu.pdf", sample_pdf)})
    assert response.status_code == 422
    assert response.json()["detail"].startswith("menu.pdf: ")


def test_salary_rejects_non_pdf(client):
    response = client.post("/api/salary", files={"file": ("a.txt", b"hello", "text/plain")})
    assert response.status_code == 400


# ---------- Compare ----------


def test_sample_comparison_never_calls_the_ai(client):
    client.app.dependency_overrides[get_facts_extractor] = ExplodingAI
    body = client.post("/api/compare/sample").json()
    assert body["is_demo"] is True
    assert "does not say which offer is better" in body["compare_note"]
    rows = {row["key"]: row for row in body["rows"]}
    assert rows["annual_ctc"]["a"]["value"] == "₹9,00,000"
    assert rows["annual_ctc"]["b"]["value"] == "₹13,60,860"
    assert rows["non_compete"]["b"]["value"] is None  # the campus offer does not state one
    assert rows["notice_period"]["a"]["source"]["verified"] is True
    assert all(row["differs"] for row in body["rows"])


def test_compare_upload_uses_one_extraction_per_document(client, sample_pdf, campus_pdf):
    calls = []

    class CountingExtractor:
        is_mock = True

        def extract(self, pages):
            calls.append(len(pages))
            from app.llm_client import MockFactsExtractor

            return MockFactsExtractor().extract(pages)

    client.app.dependency_overrides[get_facts_extractor] = CountingExtractor
    files = {"file_a": _pdf("a.pdf", sample_pdf), "file_b": _pdf("b.pdf", campus_pdf)}
    response = client.post("/api/compare", files=files)
    assert response.status_code == 200
    assert len(calls) == 2
    body = response.json()
    assert body["offer_a"]["document"]["filename"] == "a.pdf"
    assert body["offer_b"]["document"]["filename"] == "b.pdf"


def test_compare_same_document_shows_no_differences(client, sample_pdf):
    files = {"file_a": _pdf("a.pdf", sample_pdf), "file_b": _pdf("b.pdf", sample_pdf)}
    rows = client.post("/api/compare", files=files).json()["rows"]
    assert rows and not any(row["differs"] for row in rows)


def test_compare_needs_two_files(client, sample_pdf):
    response = client.post("/api/compare", files={"file_a": _pdf("a.pdf", sample_pdf)})
    assert response.status_code == 400
    assert response.json() == {"detail": "Please choose two PDF files to compare."}


@pytest.mark.parametrize(
    ("amount", "text"),
    [(None, None), (0, "₹0"), (999, "₹999"), (1000, "₹1,000"), (100000, "₹1,00,000"), (13608600, "₹1,36,08,600")],
)
def test_format_inr_uses_indian_grouping(amount, text):
    assert format_inr(amount) == text


# ---------- Chat ----------


def test_sample_chat_never_calls_the_ai(client):
    client.app.dependency_overrides[get_chat_answerer] = ExplodingAI
    body = client.post("/api/chat/sample", data={"question": "What is the notice period?"}).json()
    assert body["is_demo"] is True and body["grounded"] is True
    assert "60 days written notice" in body["citations"][0]["quote"]
    assert body["citations"][0]["verified"] is True


def test_chat_upload_in_mock_mode(client, campus_pdf):
    response = client.post(
        "/api/chat", files={"file": _pdf("offer.pdf", campus_pdf)}, data={"question": "  What is the stipend?  "}
    )
    body = response.json()
    assert response.status_code == 200
    assert body["question"] == "What is the stipend?"
    assert "INR 25,000 per month" in body["citations"][0]["quote"]
    assert body["retrieved_pages"]


def test_chat_question_not_in_document(client):
    body = client.post("/api/chat/sample", data={"question": "Is there a gym?"}).json()
    assert body["found_in_document"] is False and body["grounded"] is False
    assert body["citations"] == []


@pytest.mark.parametrize(
    ("question", "detail"),
    [("   ", "Please type a question."), ("x" * 501, "Please keep your question under 500 characters.")],
)
def test_chat_rejects_bad_questions(client, question, detail):
    response = client.post("/api/chat/sample", data={"question": question})
    assert response.status_code == 400
    assert response.json() == {"detail": detail}


def test_chat_needs_a_file_and_question(client):
    response = client.post("/api/chat", data={"question": "hi"})
    assert response.json() == {"detail": "Please choose a PDF file and type a question."}


# ---------- Limits ----------


@pytest.fixture
def limited_client(settings):
    limited = settings.model_copy(update={"tool_rate_limit_requests": 1, "chat_rate_limit_requests": 1})
    app = create_app(limited)
    app.dependency_overrides[get_settings] = lambda: limited
    with TestClient(app) as test_client:
        yield test_client


def test_tools_and_chat_have_their_own_rate_limits(limited_client, sample_pdf):
    files = {"file": _pdf("a.pdf", sample_pdf)}
    assert limited_client.post("/api/salary", files=files).status_code == 200
    blocked = limited_client.post("/api/salary", files=files)
    assert blocked.status_code == 429
    assert "salary or comparison requests" in blocked.json()["detail"]

    data = {"question": "notice?"}
    assert limited_client.post("/api/chat", files=files, data=data).status_code == 200
    assert limited_client.post("/api/chat", files=files, data=data).status_code == 429
    assert limited_client.post("/api/brief", files=files).status_code == 200  # the brief limit is separate


def test_compare_upload_size_allows_two_files(client, settings):
    too_big = b"%PDF" + b"0" * (2 * settings.max_file_bytes + 100 * 1024)
    response = client.post("/api/compare", files={"file_a": _pdf("a.pdf", too_big), "file_b": _pdf("b.pdf", b"")})
    assert response.status_code == 413
