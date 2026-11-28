"""HTTP routes. Handlers only orchestrate; the work lives in the pipeline modules."""

import logging
import time
from functools import lru_cache
from pathlib import Path, PurePath

from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from pydantic import ValidationError

from app.chat import ChatResponse
from app.compare import ComparisonResponse
from app.config import SAMPLE_BRIEF_PATH, SAMPLE_OFFER_B_PATH, SAMPLE_PDF_PATH, Settings, get_settings
from app.errors import InvalidQuestionError, LegalLensError, SampleUnavailableError
from app.listen import (
    LANGUAGE_NAMES,
    TRANSLATION_NOTE,
    GttsSynthesizer,
    ListenText,
    SpeechRequest,
    SpeechSynthesizer,
    TranslateRequest,
    english_text,
)
from app.llm_client import (
    BriefGenerator,
    ChatAnswerer,
    FactsExtractor,
    MockChatAnswerer,
    MockFactsExtractor,
    Translator,
    get_brief_generator,
    get_chat_answerer,
    get_facts_extractor,
    get_translator,
)
from app.pdf_extractor import ExtractedDocument, extract_pdf
from app.pipeline import answer_question, build_brief, build_offer_comparison, build_salary_report
from app.rate_limit import (
    enforce_chat_rate_limit,
    enforce_listen_rate_limit,
    enforce_rate_limit,
    enforce_tool_rate_limit,
)
from app.salary import SalaryResponse
from app.schemas import DISCLAIMER, BriefResponse, ClientConfig

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")

_MAX_FILENAME_CHARS = 120
_SAMPLE_B_FILENAME = "sample_campus_offer.pdf"


def _read_upload(file: UploadFile, settings: Settings) -> tuple[ExtractedDocument, str]:
    """Read one uploaded PDF into memory (never to disk) and extract its text by page."""
    data = file.file.read(settings.max_file_bytes + 1)
    document = extract_pdf(data, file.content_type, settings)
    filename = PurePath(file.filename or "document.pdf").name[:_MAX_FILENAME_CHARS]
    return document, filename


def _read_sample(path: Path, settings: Settings) -> ExtractedDocument:
    try:
        return extract_pdf(path.read_bytes(), "application/pdf", settings)
    except OSError as exc:
        logger.error("Sample PDF unavailable: %s", type(exc).__name__)
        raise SampleUnavailableError("The sample document is not available right now.") from exc


def _clean_question(question: str, settings: Settings) -> str:
    question = " ".join(question.split())
    if not question:
        raise InvalidQuestionError("Please type a question.")
    if len(question) > settings.max_question_chars:
        raise InvalidQuestionError(f"Please keep your question under {settings.max_question_chars} characters.")
    return question


# ---------- Status ----------


@router.get("/health", tags=["Status"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/config", response_model=ClientConfig, tags=["Status"])
def client_config(settings: Settings = Depends(get_settings)) -> ClientConfig:
    """Upload limits and AI mode, so the page always shows the same limits as the server enforces."""
    return ClientConfig(
        max_file_mb=settings.max_file_mb,
        max_pages=settings.max_pages,
        max_chars=settings.max_chars,
        max_question_chars=settings.max_question_chars,
        llm_mode=settings.llm_mode,
        tts_enabled=settings.enable_tts,
    )


# ---------- Brief ----------


@router.post("/brief", response_model=BriefResponse, dependencies=[Depends(enforce_rate_limit)], tags=["Brief"])
def create_brief(
    file: UploadFile = File(..., description="Offer letter, internship offer, placement offer or agreement (PDF)"),
    settings: Settings = Depends(get_settings),
    generator: BriefGenerator = Depends(get_brief_generator),
) -> BriefResponse:
    """Analyse an uploaded PDF into a four-tab brief. The file is read into memory and never stored."""
    started = time.perf_counter()
    document, filename = _read_upload(file, settings)

    brief = build_brief(document, filename, generator)
    findings = brief.findings()
    logger.info(
        "brief generated pages=%d chars=%d findings=%d verified=%d ms=%d",
        document.page_count,
        document.char_count,
        len(findings),
        sum(finding.source.verified for finding in findings),
        (time.perf_counter() - started) * 1000,
    )
    return brief


@router.post("/brief/sample", response_model=BriefResponse, tags=["Brief"])
def sample_brief(settings: Settings = Depends(get_settings)) -> BriefResponse:
    """Return the committed demo brief for the fictional sample. Never calls the AI service."""
    pages = _read_sample(SAMPLE_PDF_PATH, settings).pages
    return load_sample_brief().model_copy(update={"page_texts": pages})


@lru_cache
def load_sample_brief() -> BriefResponse:
    try:
        return BriefResponse.model_validate_json(SAMPLE_BRIEF_PATH.read_text(encoding="utf-8"))
    except (OSError, ValidationError) as exc:
        logger.error("Sample brief unavailable: %s", type(exc).__name__)
        raise SampleUnavailableError("The sample brief is not available right now.") from exc


# ---------- Salary ----------


@router.post("/salary", response_model=SalaryResponse, dependencies=[Depends(enforce_tool_rate_limit)], tags=["Salary"])
def salary_estimate(
    file: UploadFile = File(..., description="Offer letter or agreement (PDF)"),
    settings: Settings = Depends(get_settings),
    extractor: FactsExtractor = Depends(get_facts_extractor),
) -> SalaryResponse:
    """Estimate monthly in-hand pay. The AI only extracts amounts with quotes; Python does the arithmetic."""
    document, filename = _read_upload(file, settings)
    report = build_salary_report(document, filename, extractor)
    logger.info("salary estimate basis=%s components=%d", report.estimate.basis, len(report.facts.components))
    return report


@router.post("/salary/sample", response_model=SalaryResponse, tags=["Salary"])
def sample_salary(settings: Settings = Depends(get_settings)) -> SalaryResponse:
    """Salary estimate for the fictional sample agreement. Never calls the AI service."""
    document = _read_sample(SAMPLE_PDF_PATH, settings)
    return build_salary_report(document, SAMPLE_PDF_PATH.name, MockFactsExtractor(), is_demo=True)


# ---------- Compare ----------


@router.post(
    "/compare",
    response_model=ComparisonResponse,
    dependencies=[Depends(enforce_tool_rate_limit)],
    tags=["Compare"],
)
def compare_offers(
    file_a: UploadFile = File(..., description="First offer (PDF)"),
    file_b: UploadFile = File(..., description="Second offer (PDF)"),
    settings: Settings = Depends(get_settings),
    extractor: FactsExtractor = Depends(get_facts_extractor),
) -> ComparisonResponse:
    """Compare two offers side by side: key terms with verified quotes and Python-calculated pay figures."""
    first = _read_upload(file_a, settings)
    second = _read_upload(file_b, settings)
    comparison = build_offer_comparison(first, second, extractor)
    logger.info("comparison built rows=%d", len(comparison.rows))
    return comparison


@router.post("/compare/sample", response_model=ComparisonResponse, tags=["Compare"])
def sample_comparison(settings: Settings = Depends(get_settings)) -> ComparisonResponse:
    """Compare the two fictional samples (an employment agreement and a campus placement offer). No AI call."""
    first = (_read_sample(SAMPLE_PDF_PATH, settings), SAMPLE_PDF_PATH.name)
    second = (_read_sample(SAMPLE_OFFER_B_PATH, settings), _SAMPLE_B_FILENAME)
    return build_offer_comparison(first, second, MockFactsExtractor(), is_demo=True)


# ---------- Chat ----------


@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(enforce_chat_rate_limit)], tags=["Chat"])
def chat(
    file: UploadFile = File(..., description="The document to ask about (PDF)"),
    question: str = Form(..., description="Your question about the document"),
    settings: Settings = Depends(get_settings),
    answerer: ChatAnswerer = Depends(get_chat_answerer),
) -> ChatResponse:
    """Answer a question from the document, with citations verified on the server.

    The document is not stored, so the browser sends the PDF again with every question.
    """
    question = _clean_question(question, settings)
    document, _ = _read_upload(file, settings)
    response = answer_question(document, question, answerer)
    # Log sizes and outcome only: never the question or the document text.
    logger.info(
        "chat answered question_chars=%d citations=%d grounded=%s",
        len(question),
        len(response.citations),
        response.grounded,
    )
    return response


@router.post("/chat/sample", response_model=ChatResponse, tags=["Chat"])
def sample_chat(
    question: str = Form(..., description="Your question about the fictional sample agreement"),
    settings: Settings = Depends(get_settings),
) -> ChatResponse:
    """Ask about the fictional sample agreement. Uses keyword retrieval only and never calls the AI service."""
    question = _clean_question(question, settings)
    document = _read_sample(SAMPLE_PDF_PATH, settings)
    return answer_question(document, question, MockChatAnswerer(), is_demo=True)


# ---------- Listen (translation + read-aloud) ----------


def get_speech_synthesizer(settings: Settings = Depends(get_settings)) -> SpeechSynthesizer:
    if not settings.enable_tts:
        raise LegalLensError("Audio is turned off on this server.", 503)
    return GttsSynthesizer()


@router.post(
    "/translate", response_model=ListenText, dependencies=[Depends(enforce_listen_rate_limit)], tags=["Listen"]
)
def translate_summary(request: TranslateRequest, translator: Translator = Depends(get_translator)) -> ListenText:
    """The brief's summary and key terms in English (no AI call) or translated into Hindi (one AI call)."""
    if request.language == "en":
        return english_text(request)
    result = translator.translate(request.language, request.summary, request.key_points, DISCLAIMER)
    logger.info("summary translated language=%s points=%d", request.language, len(result.key_points))
    return ListenText(
        language=request.language,
        language_name=LANGUAGE_NAMES[request.language],
        summary=result.summary,
        key_points=result.key_points,
        disclaimer=result.disclaimer,
        is_translation=True,
        is_mock=translator.is_mock,
        note=TRANSLATION_NOTE,
    )


@router.post(
    "/speech",
    response_class=Response,
    dependencies=[Depends(enforce_listen_rate_limit)],
    tags=["Listen"],
    responses={200: {"content": {"audio/mpeg": {}}, "description": "MP3 audio"}},
)
def speech(request: SpeechRequest, synthesizer: SpeechSynthesizer = Depends(get_speech_synthesizer)) -> Response:
    """Read text aloud with gTTS and return an MP3. Only this text is sent to Google; nothing is stored."""
    audio = synthesizer.synthesize(request.text, request.language)
    logger.info("speech generated language=%s chars=%d bytes=%d", request.language, len(request.text), len(audio))
    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})
