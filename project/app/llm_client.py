"""AI tasks, each with a mock (default, zero API calls) and a live Groq version.

* BriefGenerator  - the four-tab brief
* FactsExtractor  - key terms and pay amounts for the salary estimate and the comparison
* ChatAnswerer    - answers a question from retrieved document chunks
* Translator      - translates the brief's summary into Hindi
"""

import json
import logging
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol, TypeVar

import groq
from fastapi import Depends
from pydantic import ValidationError

from app.chat import NOT_FOUND_ANSWER, Chunk, LLMChatAnswer, best_sentence
from app.config import (
    MOCK_FACTS_A_PATH,
    MOCK_FACTS_B_PATH,
    MOCK_LLM_OUTPUT_PATH,
    MOCK_TRANSLATIONS_PATH,
    Settings,
    get_settings,
)
from app.errors import LLMServiceError
from app.grounding import normalize
from app.listen import LLMTranslation
from app.offer_facts import LLMOfferFacts
from app.prompts import (
    build_chat_messages,
    build_facts_messages,
    build_messages,
    build_repair_message,
    build_translate_messages,
)
from app.schemas import CitedSource, LLMBrief

logger = logging.getLogger(__name__)

T = TypeVar("T")

BUSY_MESSAGE = "The AI service is busy right now. Please try again shortly."
UNAVAILABLE_MESSAGE = "The AI service is unavailable right now. Please try again later."
BAD_RESPONSE_MESSAGE = "The AI response could not be processed. Please try again."


class BriefGenerator(Protocol):
    is_mock: bool

    def generate(self, pages: list[str]) -> LLMBrief: ...


class FactsExtractor(Protocol):
    is_mock: bool

    def extract(self, pages: list[str]) -> LLMOfferFacts: ...


class ChatAnswerer(Protocol):
    is_mock: bool

    def answer(self, question: str, excerpts: list[Chunk]) -> LLMChatAnswer: ...


class Translator(Protocol):
    is_mock: bool

    def translate(self, language: str, summary: str, key_points: list[str], disclaimer: str) -> LLMTranslation: ...


def parse_brief(raw: str) -> LLMBrief:
    """Parse and validate model output. Raises ValidationError for bad JSON or wrong shape."""
    return LLMBrief.model_validate_json(raw)


@lru_cache(maxsize=4)
def load_fixture(path: Path) -> LLMBrief:
    """Parse the mock fixture once; the pipeline never mutates it."""
    return parse_brief(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def shared_groq_client(api_key: str, timeout_s: float) -> groq.Groq:
    """One client per key, so HTTP connections are pooled and reused across requests."""
    return groq.Groq(api_key=api_key, timeout=timeout_s, max_retries=0)


class MockBriefGenerator:
    """Returns a fixed, hand-written brief for the fictional sample. Makes no network calls."""

    is_mock = True

    def __init__(self, fixture_path: Path = MOCK_LLM_OUTPUT_PATH) -> None:
        self._fixture_path = fixture_path

    def generate(self, pages: list[str]) -> LLMBrief:
        return load_fixture(self._fixture_path)


@lru_cache(maxsize=4)
def load_facts_fixture(path: Path) -> LLMOfferFacts:
    return LLMOfferFacts.model_validate_json(path.read_text(encoding="utf-8"))


class MockFactsExtractor:
    """Returns hand-written facts for the two fictional samples. Makes no network calls.

    The campus placement sample is recognised by its title; anything else gets the agreement's facts.
    """

    is_mock = True

    def extract(self, pages: list[str]) -> LLMOfferFacts:
        is_campus_offer = "campus placement offer" in normalize(" ".join(pages))
        return load_facts_fixture(MOCK_FACTS_B_PATH if is_campus_offer else MOCK_FACTS_A_PATH)


class MockChatAnswerer:
    """Answers without AI: quotes the sentence that best matches the question from the top retrieved chunk."""

    is_mock = True

    def answer(self, question: str, excerpts: list[Chunk]) -> LLMChatAnswer:
        if not excerpts:
            return LLMChatAnswer(answer=NOT_FOUND_ANSWER, found_in_document=False)
        top = excerpts[0]
        return LLMChatAnswer(
            answer=(
                f"AI answers are off (mock mode), so here is the passage on page {top.page} that best matches "
                "your question. Read the quote below for the answer."
            ),
            citations=[CitedSource(page=top.page, quote=best_sentence(question, top))],
        )


@lru_cache(maxsize=2)
def load_translations(path: Path) -> dict[str, LLMTranslation]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {language: LLMTranslation.model_validate(value) for language, value in raw.items()}


class MockTranslator:
    """Returns a pre-written translation of the fictional sample brief. Makes no network calls."""

    is_mock = True

    def translate(self, language: str, summary: str, key_points: list[str], disclaimer: str) -> LLMTranslation:
        return load_translations(MOCK_TRANSLATIONS_PATH)[language]


class GroqJsonClient:
    """One Groq JSON-mode chat completion per task, with at most one repair retry on invalid output."""

    is_mock = False

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self._settings = settings
        self._client = client or shared_groq_client(settings.groq_api_key, settings.groq_timeout_s)

    def _complete_validated(self, messages: list[dict[str, str]], parse: Callable[[str], T]) -> T:
        raw = self._complete(messages)
        try:
            return parse(raw)
        except ValidationError as first_error:
            logger.warning("LLM output failed validation; attempting one repair")
            messages = [*messages, {"role": "assistant", "content": raw}, build_repair_message(str(first_error))]

        raw = self._complete(messages)
        try:
            return parse(raw)
        except ValidationError as exc:
            logger.warning("LLM output failed validation after repair")
            raise LLMServiceError(BAD_RESPONSE_MESSAGE) from exc

    def _complete(self, messages: list[dict[str, str]]) -> str:
        options: dict[str, Any] = {}
        if self._settings.groq_reasoning_effort:
            options["reasoning_effort"] = self._settings.groq_reasoning_effort
        try:
            response = self._client.chat.completions.create(
                model=self._settings.groq_model,
                messages=messages,
                temperature=self._settings.groq_temperature,
                max_tokens=self._settings.groq_max_tokens,
                response_format={"type": "json_object"},
                **options,
            )
        except (groq.RateLimitError, groq.APITimeoutError) as exc:
            logger.warning("Groq busy: %s", type(exc).__name__)
            raise LLMServiceError(BUSY_MESSAGE) from exc
        except groq.NotFoundError as exc:
            logger.error("Groq model not found: %s (check GROQ_MODEL)", self._settings.groq_model)
            raise LLMServiceError(UNAVAILABLE_MESSAGE) from exc
        except groq.APIError as exc:
            logger.error("Groq API error: %s", type(exc).__name__)
            raise LLMServiceError(UNAVAILABLE_MESSAGE) from exc
        return response.choices[0].message.content or ""


class GroqBriefGenerator(GroqJsonClient):
    def generate(self, pages: list[str]) -> LLMBrief:
        return self._complete_validated(build_messages(pages), parse_brief)


class GroqFactsExtractor(GroqJsonClient):
    def extract(self, pages: list[str]) -> LLMOfferFacts:
        return self._complete_validated(build_facts_messages(pages), LLMOfferFacts.model_validate_json)


class GroqChatAnswerer(GroqJsonClient):
    def answer(self, question: str, excerpts: list[Chunk]) -> LLMChatAnswer:
        messages = build_chat_messages(question, [(chunk.page, chunk.text) for chunk in excerpts])
        return self._complete_validated(messages, LLMChatAnswer.model_validate_json)


class GroqTranslator(GroqJsonClient):
    def translate(self, language: str, summary: str, key_points: list[str], disclaimer: str) -> LLMTranslation:
        messages = build_translate_messages(language, summary, key_points, disclaimer)
        return self._complete_validated(messages, LLMTranslation.model_validate_json)


def _use_groq(settings: Settings) -> bool:
    """True in live mode. Never falls back silently from groq to mock."""
    if settings.llm_mode != "groq":
        return False
    if not settings.groq_api_key:
        raise LLMServiceError("Live AI mode is enabled but no API key is configured.", 503)
    return True


def get_brief_generator(settings: Settings = Depends(get_settings)) -> BriefGenerator:
    return GroqBriefGenerator(settings) if _use_groq(settings) else MockBriefGenerator()


def get_facts_extractor(settings: Settings = Depends(get_settings)) -> FactsExtractor:
    return GroqFactsExtractor(settings) if _use_groq(settings) else MockFactsExtractor()


def get_chat_answerer(settings: Settings = Depends(get_settings)) -> ChatAnswerer:
    return GroqChatAnswerer(settings) if _use_groq(settings) else MockChatAnswerer()


def get_translator(settings: Settings = Depends(get_settings)) -> Translator:
    return GroqTranslator(settings) if _use_groq(settings) else MockTranslator()
