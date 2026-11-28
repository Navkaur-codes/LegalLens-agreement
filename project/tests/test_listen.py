"""Listen feature: translation (mock and fake Groq) and read-aloud audio with a fake gTTS. No network."""

import json
import sys
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import api
from app.config import get_settings
from app.listen import GTTS_VOICES, MAX_SPEECH_CHARS, GttsSynthesizer, ListenText, SpeechServiceError, speech_script
from app.llm_client import GroqTranslator, MockTranslator, get_translator
from app.main import create_app
from app.middleware import SECURITY_HEADERS
from app.prompts import TRANSLATE_SYSTEM_PROMPT, build_translate_messages
from app.schemas import DISCLAIMER

BODY = {"language": "hi", "summary": "An employment agreement.", "key_points": ["Notice period: 60 days", "  "]}


class FakeSynthesizer:
    calls: list[tuple[str, str]] = []

    def synthesize(self, text: str, language: str) -> bytes:
        FakeSynthesizer.calls.append((text, language))
        return b"ID3-fake-mp3"


class ExplodingTranslator:
    is_mock = False

    def translate(self, *args):
        raise AssertionError("English must not call the AI")


@pytest.fixture
def listen_client(client):
    FakeSynthesizer.calls = []
    client.app.dependency_overrides[api.get_speech_synthesizer] = FakeSynthesizer
    return client


# ---------- Translation ----------


def test_english_needs_no_ai_call(listen_client):
    listen_client.app.dependency_overrides[get_translator] = ExplodingTranslator
    body = listen_client.post("/api/translate", json={**BODY, "language": "en"}).json()
    assert body["is_translation"] is False
    assert body["summary"] == "An employment agreement."
    assert body["key_points"] == ["Notice period: 60 days"]  # blank points dropped
    assert body["disclaimer"] == DISCLAIMER


def test_mock_mode_returns_prewritten_hindi_translation(listen_client):
    script_char = "क"
    body = listen_client.post("/api/translate", json=BODY).json()
    assert body["is_translation"] is True and body["is_mock"] is True
    assert script_char in body["summary"]
    assert "INR 9,00,000" in " ".join(body["key_points"])  # amounts are kept as written
    assert "LegalLens" in body["disclaimer"]
    assert "Machine translation" in body["note"]


@pytest.mark.parametrize(
    "body",
    [
        {**BODY, "language": "fr"},
        {**BODY, "language": "pa"},  # Punjabi was removed
        {**BODY, "summary": ""},
        {**BODY, "summary": "x" * 2001},
        {**BODY, "key_points": ["p"] * 11},
    ],
)
def test_translate_rejects_bad_requests(listen_client, body):
    response = listen_client.post("/api/translate", json=body)
    assert response.status_code == 400
    assert "English or Hindi" in response.json()["detail"]


def test_groq_translator_keeps_amounts_and_repairs_once(settings):
    reply = json.dumps({"summary": "सारांश", "key_points": ["नोटिस अवधि: 60 दिन"], "disclaimer": "अस्वीकरण"})
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        content = "not json" if len(calls) == 1 else reply
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    fake = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    result = GroqTranslator(settings, client=fake).translate("hi", "Summary", ["Notice period: 60 days"], DISCLAIMER)

    assert result.summary == "सारांश" and len(calls) == 2
    system, user = calls[0]["messages"][:2]
    assert "Hindi" in system["content"] and "Devanagari" in system["content"]
    assert "<key_points>\n- Notice period: 60 days\n</key_points>" in user["content"]


def test_translate_prompt_rules():
    for rule in ("Translate faithfully", "exactly as written", "never tell the reader what they must do", "data"):
        assert rule in TRANSLATE_SYSTEM_PROMPT
    system, user = build_translate_messages("hi", "S", [], "D")
    assert "Hindi" in system["content"] and "Devanagari" in system["content"]
    assert "(none)" in user["content"]


def test_mock_translator_has_hindi():
    result = MockTranslator().translate("hi", "s", [], "d")
    assert result.summary and result.key_points and result.disclaimer


# ---------- Speech ----------


def test_speech_returns_mp3_without_storing(listen_client):
    response = listen_client.post("/api/speech", json={"language": "hi", "text": "नमस्ते"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.headers["cache-control"] == "no-store"
    assert response.content == b"ID3-fake-mp3"
    assert FakeSynthesizer.calls == [("नमस्ते", "hi")]


@pytest.mark.parametrize(
    "body", [{"language": "hi", "text": ""}, {"language": "hi", "text": "x" * (MAX_SPEECH_CHARS + 1)}]
)
def test_speech_rejects_bad_text(listen_client, body):
    assert listen_client.post("/api/speech", json=body).status_code == 400


def test_speech_can_be_turned_off(settings):
    off = settings.model_copy(update={"enable_tts": False})
    app = create_app(off)
    app.dependency_overrides[get_settings] = lambda: off
    with TestClient(app) as test_client:
        response = test_client.post("/api/speech", json={"language": "en", "text": "hello"})
        assert response.status_code == 503
        assert test_client.get("/api/config").json()["tts_enabled"] is False


def test_gtts_synthesizer_uses_the_right_voice(monkeypatch):
    seen = {}

    class FakeGTTS:
        def __init__(self, text, **voice):
            seen.update(voice, text=text)

        def write_to_fp(self, buffer):
            buffer.write(b"mp3")

    monkeypatch.setitem(sys.modules, "gtts", SimpleNamespace(gTTS=FakeGTTS, gTTSError=RuntimeError))
    assert GttsSynthesizer().synthesize("Hello", "en") == b"mp3"
    assert seen == {"text": "Hello", **GTTS_VOICES["en"]}  # Indian English accent


def test_lines_are_spoken_in_parallel_but_joined_in_order(monkeypatch):
    import time

    class SlowGTTS:
        def __init__(self, text, **voice):
            self.text = text

        def write_to_fp(self, buffer):
            time.sleep(0.05 if self.text == "first" else 0)  # the first line finishes last
            buffer.write(self.text.encode())

    monkeypatch.setitem(sys.modules, "gtts", SimpleNamespace(gTTS=SlowGTTS, gTTSError=RuntimeError))
    assert GttsSynthesizer().synthesize("first\n\n second \nthird", "hi") == b"firstsecondthird"
    # Sentences are split too, including at the Hindi full stop "।".
    assert GttsSynthesizer().synthesize("first। second. third", "hi") == "first।second.third".encode()


def test_gtts_failure_becomes_friendly_502(monkeypatch):
    class FakeConnectionError(Exception):
        pass

    class BrokenGTTS:
        def __init__(self, text, **voice):
            pass

        def write_to_fp(self, buffer):
            raise FakeConnectionError("Failed to connect")

    monkeypatch.setitem(sys.modules, "gtts", SimpleNamespace(gTTS=BrokenGTTS, gTTSError=FakeConnectionError))
    with pytest.raises(SpeechServiceError) as info:
        GttsSynthesizer().synthesize("Hello", "hi")
    assert "audio service is unavailable" in info.value.message


def test_speech_script_order():
    text = ListenText(
        language="hi", language_name="Hindi", summary="S", key_points=["A", "B"], disclaimer="D", is_translation=True
    )
    assert speech_script(text) == "S\nA\nB\nD"


def test_csp_allows_audio_from_blob_urls(client):
    assert "media-src 'self' blob:" in SECURITY_HEADERS["Content-Security-Policy"]
    assert "media-src 'self' blob:" in client.get("/").headers["Content-Security-Policy"]


def test_listen_has_its_own_rate_limit(settings):
    limited = settings.model_copy(update={"listen_rate_limit_requests": 1})
    app = create_app(limited)
    app.dependency_overrides[get_settings] = lambda: limited
    app.dependency_overrides[api.get_speech_synthesizer] = FakeSynthesizer
    with TestClient(app) as test_client:
        assert test_client.post("/api/translate", json=BODY).status_code == 200
        blocked = test_client.post("/api/speech", json={"language": "en", "text": "hi"})
        assert blocked.status_code == 429
        assert "translation or audio requests" in blocked.json()["detail"]
