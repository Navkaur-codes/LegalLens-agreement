"""Chat ("ask your document"): retrieval-augmented answers with server-verified citations.

1. Split the document into small chunks that remember their page number.
2. Retrieve the chunks most relevant to the question with BM25 (a classic keyword-ranking formula).
3. Send only those chunks to the model, which answers in JSON and cites verbatim quotes.
4. Verify every cited quote against the full document on the server (same grounding as the brief).

The document is processed in memory per request and never stored, so every question re-sends the PDF.
"""

import math
import re
from collections import Counter
from dataclasses import dataclass

from pydantic import BaseModel, Field, field_validator

from app.grounding import normalize_pages, verify_source
from app.schemas import DISCLAIMER, VERIFICATION_NOTE, CitedSource, VerifiedSource

CHUNK_CHARS = 700
TOP_K = 4
MAX_CITATIONS = 3
_BM25_K1 = 1.5
_BM25_B = 0.75
_SHORT_LINE_CHARS = 80  # body text lines in a wrapped paragraph are longer than this

_WORD = re.compile(r"[a-z0-9]+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
_HEADING = re.compile(r"^(\d+\.\s+[A-Z]|(annexure|schedule)\b)", re.IGNORECASE)
_STOPWORD_TEXT = (
    "a an and are as at be by can do does for from has have how i if in is it its me my of on or our shall "
    "should so that the their there this to was what when where which who will with would you your"
)
STOPWORDS = frozenset(_STOPWORD_TEXT.split())

NOT_FOUND_ANSWER = "I could not find anything about this in your document."


@dataclass(frozen=True)
class Chunk:
    page: int  # 1-based
    text: str


def tokenize(text: str) -> list[str]:
    """Lowercase words without stopwords; a trailing "s" is dropped so "days" matches "day"."""
    words = _WORD.findall(text.lower())
    return [word[:-1] if len(word) > 3 and word.endswith("s") else word for word in words if word not in STOPWORDS]


def chunk_pages(pages: list[str], max_chars: int = CHUNK_CHARS) -> list[Chunk]:
    """Group each page's lines into chunks of about max_chars, never crossing a page boundary.

    A chunk preferably starts at a clause heading and ends at the end of a paragraph, so a clause is not cut
    in half. A chunk is only cut mid-paragraph if it grows past twice the target size.
    """
    chunks: list[Chunk] = []
    for number, page in enumerate(pages, start=1):
        current: list[str] = []
        size = 0
        for line in page.splitlines():
            previous = current[-1] if current else ""
            paragraph_ended = len(previous) < _SHORT_LINE_CHARS and not is_heading(previous)
            new_clause = is_heading(line) and size > max_chars // 2
            full = size + len(line) > max_chars and paragraph_ended
            if current and (new_clause or full or size + len(line) > 2 * max_chars):
                chunks.append(Chunk(number, "\n".join(current)))
                current, size = [], 0
            current.append(line)
            size += len(line) + 1
        if current:
            chunks.append(Chunk(number, "\n".join(current)))
    return chunks


def retrieve(question: str, chunks: list[Chunk], k: int = TOP_K) -> list[Chunk]:
    """Return up to k chunks ranked by BM25 score; chunks that share no word with the question are skipped."""
    query = set(tokenize(question))
    if not query or not chunks:
        return []
    docs = [Counter(tokenize(chunk.text)) for chunk in chunks]
    avg_len = sum(sum(doc.values()) for doc in docs) / len(docs) or 1
    doc_freq = Counter(term for doc in docs for term in query if term in doc)

    def score(doc: Counter) -> float:
        length = sum(doc.values())
        total = 0.0
        for term in query:
            if term not in doc:
                continue
            idf = math.log(1 + (len(docs) - doc_freq[term] + 0.5) / (doc_freq[term] + 0.5))
            tf = doc[term]
            total += idf * tf * (_BM25_K1 + 1) / (tf + _BM25_K1 * (1 - _BM25_B + _BM25_B * length / avg_len))
        return total

    scored = sorted(((score(doc), index) for index, doc in enumerate(docs)), key=lambda item: (-item[0], item[1]))
    return [chunks[index] for value, index in scored[:k] if value > 0]


def sentences(text: str) -> list[str]:
    """Split text into sentences. A short line (a heading, a list item, a paragraph's last line) also ends a
    sentence, so clause headings and salary-table rows are not glued to the text that follows them."""
    blocks: list[str] = []
    current: list[str] = []
    for line in text.splitlines():
        current.append(line.strip())
        if len(line) < _SHORT_LINE_CHARS:
            blocks.append(" ".join(current))
            current = []
    if current:
        blocks.append(" ".join(current))
    parts = []
    for block in blocks:
        # Keep "12. Non-Compete" whole instead of splitting it after "12."
        parts += [block] if is_heading(block) else _SENTENCE_END.split(block)
    return [part.strip() for part in parts if part.strip()]


def is_heading(text: str) -> bool:
    """A numbered clause heading ("7. Service Bond") or an annexure/schedule title."""
    return len(text) < _SHORT_LINE_CHARS and not text.endswith(".") and bool(_HEADING.match(text))


def best_sentence(question: str, chunk: Chunk) -> str:
    """The sentence that best matches the question (used by mock mode).

    Each sentence is scored together with the clause heading above it, so "Is there a service bond?" finds the
    first sentence under "7. Service Bond". Headings themselves are never returned; earlier sentences win ties.
    """
    query = set(tokenize(question))
    heading = ""
    best, best_score = chunk.text, -1
    for sentence in sentences(chunk.text):
        if is_heading(sentence):
            heading = sentence
            continue
        score = len(query & set(tokenize(f"{heading} {sentence}")))
        if score > best_score:
            best, best_score = sentence, score
    return best


# ---------- Model output and API response ----------


class LLMChatAnswer(BaseModel):
    """Exactly what the chat model must return."""

    answer: str
    found_in_document: bool = True
    citations: list[CitedSource] = Field(default_factory=list)

    @field_validator("citations")
    @classmethod
    def _limit(cls, value: list[CitedSource]) -> list[CitedSource]:
        return [citation for citation in value if citation.quote and citation.quote.strip()][:MAX_CITATIONS]


class ChatResponse(BaseModel):
    question: str
    answer: str
    found_in_document: bool
    citations: list[VerifiedSource]
    grounded: bool  # at least one citation was verified in the document
    retrieved_pages: list[int]
    is_demo: bool = False
    is_mock: bool = False
    verification_note: str = VERIFICATION_NOTE
    disclaimer: str = DISCLAIMER


def ground_answer(answer: LLMChatAnswer, pages: list[str]) -> list[VerifiedSource]:
    normalized = normalize_pages(pages)
    return [verify_source(citation, normalized) for citation in answer.citations]
