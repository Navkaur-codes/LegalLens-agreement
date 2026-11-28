"""Listen to your summary: the brief's summary in English or Hindi, as text and as speech (gTTS).

* Translation into Hindi is one LLM call that translates the brief's own summary and key terms;
  English needs no AI call. Mock mode returns a pre-written translation of the fictional sample brief.
* Speech uses gTTS, which sends ONLY the short summary text (never the document) to Google's
  text-to-speech service and returns an MP3. Nothing is stored. ENABLE_TTS=false turns it off.
"""

import io
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Literal, Protocol

from pydantic import BaseModel, Field, field_validator

from app.errors import LegalLensError
from app.schemas import DISCLAIMER

logger = logging.getLogger(__name__)

# Sentence ends in English and Hindi ("।" is the danda full stop).
_SENTENCE_END = re.compile(r"(?<=[.!?।])\s+")

Language = Literal["en", "hi"]
LANGUAGE_NAMES: dict[str, str] = {"en": "English", "hi": "हिन्दी (Hindi)"}
# gTTS settings per language; "co.in" gives English an Indian accent.
GTTS_VOICES: dict[str, dict[str, str]] = {
    "en": {"lang": "en", "tld": "co.in"},
    "hi": {"lang": "hi"},
}

MAX_SUMMARY_CHARS = 2000
MAX_KEY_POINTS = 10
MAX_KEY_POINT_CHARS = 300
MAX_SPEECH_CHARS = 4000

TRANSLATION_NOTE = (
    "Machine translation of the English brief. If anything is unclear, the English version and your original "
    "document are the reference."
)
SPEECH_PRIVACY_NOTE = (
    "Audio is made by Google's text-to-speech service: only this summary text is sent to it, never your document."
)
SPEECH_UNAVAILABLE = "The audio service is unavailable right now. Please try again shortly."


class SpeechServiceError(LegalLensError):
    """gTTS could not reach Google or returned an error."""

    status_code = 502


# ---------- Requests and responses ----------


class TranslateRequest(BaseModel):
    language: Language
    summary: str = Field(min_length=1, max_length=MAX_SUMMARY_CHARS)
    key_points: list[str] = Field(default_factory=list, max_length=MAX_KEY_POINTS)

    @field_validator("key_points")
    @classmethod
    def _short_points(cls, value: list[str]) -> list[str]:
        return [point.strip()[:MAX_KEY_POINT_CHARS] for point in value if point.strip()]


class LLMTranslation(BaseModel):
    """Exactly what the translation model must return."""

    summary: str
    key_points: list[str] = Field(default_factory=list)
    disclaimer: str


class ListenText(BaseModel):
    """The API response for POST /api/translate."""

    language: Language
    language_name: str
    summary: str
    key_points: list[str]
    disclaimer: str
    is_translation: bool
    is_mock: bool = False
    note: str | None = None
    speech_note: str = SPEECH_PRIVACY_NOTE


class SpeechRequest(BaseModel):
    language: Language
    text: str = Field(min_length=1, max_length=MAX_SPEECH_CHARS)


# ---------- Speech ----------


class SpeechSynthesizer(Protocol):
    def synthesize(self, text: str, language: str) -> bytes: ...


class GttsSynthesizer:
    """Text → MP3 with gTTS.

    gTTS makes one HTTPS request to Google per ~100 characters, one after another, so a full summary took ~30 s.
    Each sentence (of the summary, key points and disclaimer) is therefore spoken in parallel and the MP3 parts
    are joined in order. MP3 frames can simply be concatenated, which is also how gTTS joins its own pieces.
    """

    max_workers = 6

    def synthesize(self, text: str, language: str) -> bytes:
        from gtts import gTTS, gTTSError  # imported here so the app starts even if gTTS is missing

        def speak(part: str) -> bytes:
            buffer = io.BytesIO()
            gTTS(text=part, **GTTS_VOICES[language]).write_to_fp(buffer)
            return buffer.getvalue()

        parts = [part.strip() for line in text.splitlines() for part in _SENTENCE_END.split(line) if part.strip()]
        try:
            with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
                return b"".join(pool.map(speak, parts))  # map keeps the original order
        except (gTTSError, OSError, ValueError) as exc:
            logger.warning("gTTS failed: %s", type(exc).__name__)
            raise SpeechServiceError(SPEECH_UNAVAILABLE) from exc


def english_text(request: TranslateRequest) -> ListenText:
    """English needs no translation and no AI call."""
    return ListenText(
        language="en",
        language_name=LANGUAGE_NAMES["en"],
        summary=request.summary,
        key_points=request.key_points,
        disclaimer=DISCLAIMER,
        is_translation=False,
    )


def speech_script(text: ListenText) -> str:
    """The text that is read aloud: summary, key points, then the disclaimer."""
    return "\n".join([text.summary, *text.key_points, text.disclaimer])
