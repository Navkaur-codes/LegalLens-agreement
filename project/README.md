# LegalLens — Offer Letter Explainer

> Understand your offer letter before you sign: a plain-language brief, an estimate of your monthly in-hand salary, a side-by-side comparison of two offers, and answers to your own questions. Every point links back to the page and exact text it came from.

**Final project for the 6-week _Gen AI with Python_ training**: Python, FastAPI, Pydantic, Groq LLMs, prompt engineering, retrieval-augmented generation (RAG) and text-to-speech (gTTS).

> **Disclaimer:** LegalLens provides general legal information to help you understand your document. It is not legal advice and does not assess whether any clause is valid or enforceable. For decisions, consult a qualified lawyer or your HR team. Salary figures are estimates, not tax or financial advice.

---

## Contents

[The problem](#the-problem) · [Features](#features) · [Quick start](#quick-start) · [How it works](#how-it-works) · [Testing](#testing) · [API](#api) · [Project structure](#project-structure) · [Security & privacy](#security--privacy) · [Limitations](#limitations)

## The problem

Students and employees in India often sign job offers, internship offers, campus placement offers and employment agreements without fully understanding them. Terms such as **CTC versus in-hand pay, notice periods, service bonds, probation, non-compete clauses, stipends and offer conditions** (for example "no pending backlogs") are written in dense language. A lawyer feels like overkill for "just an offer letter", so people sign first and discover the terms later.

## Features

| Feature | What you get | How it uses Gen AI |
|---|---|---|
| **Brief (4 tabs)** | **Overview** (summary, offer type, key terms) · **Responsibilities & Deadlines** · **Clauses to Review** (with neutral questions for HR or a lawyer) · **Action Plan** (deadline checklist, missing or unclear information, next steps, all questions in one copyable list) | One LLM call returns a structured JSON brief, validated by Pydantic |
| **Internship & campus placement offers** | Offer type detected (employment / internship / campus placement); stipend, duration, offer conditions and training commitments covered | Prompt engineering: the prompts define each offer type and what to look for |
| **In-hand salary** | CTC → estimated monthly in-hand pay, a step-by-step breakdown, and every assumption listed | The LLM only **extracts** amounts with quotes; **Python does all the arithmetic** |
| **Compare two offers** | Side-by-side table: pay, role, location, joining date, probation, notice, bond, non-compete, hours, leave | One extraction per offer, then a table built in Python. It shows differences and never says which offer is "better" |
| **Ask your document** | Ask a question and get an answer with quotes checked against your PDF | **RAG**: chunk the document, retrieve the relevant chunks with BM25, and the LLM answers only from those |
| **Listen in your language** | The summary and key terms in **English or Hindi (हिन्दी)**, read aloud, with an MP3 download | One LLM call translates the brief (English needs none); **gTTS** turns it into speech |
| **Swagger API docs** | Interactive docs at **`/docs`** to try every endpoint | — |
| **Demo without an API key** | **View sample brief**, **View sample comparison** and sample chat use fictional documents | No AI calls at all |

### The interface

A "Campus" theme (university maroon, gold, ivory and serif headings), built for presenting the project:

- **Evidence view:** every finding, salary figure and chat citation has a *View in document* button that opens the page of your PDF with the exact quote highlighted. It is the trust rule below, made visible.
- **Stat tiles** at the top of the brief: offer type, notice period, items to clarify, sources verified, and in-hand pay (calculated on demand).
- **Salary chart:** a stacked bar showing where the CTC goes (in-hand pay, tax, PF, employer contributions, variable pay).
- **Deadlines timeline** in the Action Plan, colour-coded by deadline, date and notice.
- **Smarter comparison:** "8 of 15 differ" summary chips, and differing rows highlighted.
- **Chat bubbles** with a typing indicator and clickable page citations.
- **Branded report:** *Download brief* prints a cover page (document, date, project), every tab on its own page, the sources and the disclaimer.
- **Polish:** a progress bar with skeleton cards while loading, toast notifications, gentle animations (switched off when the system asks for reduced motion), and a home page with one-click samples and a "Built with" strip.

### The trust rule behind every feature

Every finding, answer and amount carries a **source** (page, section and a verbatim quote) with a badge:

- **✓ Source verified**: the server found the quoted text in your document, and corrected the page if the model cited the wrong one.
- **⚠ Source not verified**: the quote could not be confirmed.

The `verified` flag does not exist in any schema the model fills in, so **the AI can never mark its own work as verified**. Salaries have a second check: an amount is used in a calculation only if that exact number appears inside its verified quote (`amount_verified`). Anything else is listed as "not used in the estimate".

> Source verification checks that the quoted text appears in your document. It does not confirm that the explanation is legally accurate.

### Deliberate boundaries

LegalLens explains what a document says. It never calls clauses "risky", "invalid", "unfair" or "unenforceable", never tells you what you "must" do (it says what *the document states*), never predicts legal outcomes, and never ranks offers. It declines documents that are not employment-related.

## Quick start

Requires **Python 3.11+** (3.12 recommended). Node 18+ is needed only for the frontend tests.

```bash
git clone <your-repo-url> legallens
cd legallens
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Open **http://localhost:8000** for the app and **http://localhost:8000/docs** for the API docs. Stop the server with **Ctrl + C**. If port 8000 is busy, add `--port 8001`.

### Mock mode vs. live AI

| | **Mock mode** (default) | **Live mode** |
|---|---|---|
| Setting | `LLM_MODE=mock` | `LLM_MODE=groq` + `GROQ_API_KEY` |
| AI calls | None | Groq (`openai/gpt-oss-120b` by default) |
| Brief | A fixed sample brief, with a "placeholder result" banner | A real brief for your file |
| Salary / Compare | The fictional campus offer gets its own figures; other files get the sample agreement's figures | Real figures from your file |
| Ask your document | Works on your file: quotes the best-matching sentence, without AI | The AI answers from the retrieved passages |
| Hindi | A pre-written translation of the sample brief | The AI translates your brief |
| Non-employment check | Not triggered | Declined with HTTP 422 |

To turn on live mode, copy the example settings and add your key. **Never commit `.env`**; it is already in `.gitignore`.

```bash
copy .env.example .env            # macOS/Linux: cp .env.example .env
```

Then set `LLM_MODE=groq` and `GROQ_API_KEY=<your key>` in `.env`, and restart the server. The app never switches from `groq` to `mock` silently. If the key is missing, it shows a clear error.

**AI calls per action (live mode):** brief 1 · salary 1 · comparison 2 · each chat question 1 · Hindi translation 1 (English 0). Each can add at most one repair retry if the AI returns invalid JSON.

**Audio (both modes):** pressing *Play audio* sends the summary text, never the document, to Google's text-to-speech service through gTTS, so it needs internet access. Set `ENABLE_TTS=false` to turn audio off.

## How it works

```mermaid
flowchart LR
    A[Upload PDF] --> B[Size check + rate limit]
    B --> C[Validate & extract text by page<br/>PyMuPDF]
    C --> D{Feature}
    D -->|Brief| E[LLM: brief JSON]
    D -->|Salary / Compare| F[LLM: extract facts + amounts]
    D -->|Chat| G[Chunk → BM25 retrieve → LLM answer]
    E --> H[Pydantic validation<br/>+ max 1 repair retry]
    F --> H
    G --> H
    H --> I[Server-side grounding<br/>verify every quote]
    I --> J[Python: salary maths,<br/>comparison table]
    J --> K[Browser renders with textContent]
```

1. **Reject oversized uploads early** using `Content-Length`, before the body is read (two files allowed for a comparison).
2. **Validate** the PDF: content type and `%PDF` signature, ≤ 5 MB, not password-protected, ≤ 10 pages, 200–18,000 characters of text.
3. **Call the LLM** in JSON mode. The document is wrapped as `<page n="1">…</page>`, so the model can cite pages and treats the text as data, not instructions.
4. **Validate** the output with Pydantic. Unknown values become `other`; one repair retry is allowed, then a friendly 502.
5. **Ground** every quote on the server: normalise the text (Unicode, quotes, dashes, whitespace, case), then search the cited page first and every page after that.
6. **Calculate in Python:** the salary estimate and the comparison table use only verified amounts.
7. **Render** in the browser with `textContent` only, never `innerHTML`.

### Salary estimate (`app/salary.py`, pure Python)

| Step | Rule |
|---|---|
| Fixed pay | Verified basic + HRA + allowances. If there is no breakdown, the verified stated CTC is used and that assumption is shown |
| Not in the monthly figure | Employer PF, gratuity, insurance, variable pay, one-time bonuses (shown separately) |
| Your PF | Equal to the employer's PF if stated, else 12% of basic; if neither amount is stated, none is deducted (and the estimate says so) |
| Professional tax | ₹2,400 a year (varies by state) |
| Income tax | New regime, FY 2025-26 slabs: ₹75,000 standard deduction, section 87A rebate up to ₹12 lakh taxable income (with marginal relief), 4% cess |
| In-hand per month | (fixed pay − your PF − professional tax − income tax) ÷ 12 |

All tax numbers live in a single `TaxRules` dataclass, so a slab change is a one-line update. In a comparison, the professional-tax and tax-regime lines appear for both offers because the same rules apply to everyone. The other assumptions depend on each document.

### Ask your document (`app/chat.py`, RAG)

1. **Chunk:** split pages into ~700-character chunks that start at clause headings and keep their page number.
2. **Retrieve:** rank chunks with **BM25** (a classic keyword-ranking formula, about 20 lines of Python, no extra dependencies) and keep the top 4.
3. **Generate:** the LLM answers only from those excerpts, cites verbatim quotes, and says when the document does not cover the question.
4. **Verify:** each citation is checked against the **whole** document.

The PDF is never stored, so the browser re-sends it with each question.

Example questions: *What is the notice period?* · *Is there a service bond?* · *What happens if I leave before 36 months?* · *Can I do freelance work?* · *Is the internship remote?* · *Who owns the code I write?* A question the document doesn't cover (*Is there a gym?*) returns **"Not found in your document"**.

### Listen in your language (`app/listen.py`, gTTS)

1. **English** is the brief itself, so no request or AI call is needed.
2. **Hindi:** `POST /api/translate` sends the brief's summary and key points (not the document) to the LLM, with rules to translate faithfully, keep names, dates and amounts exactly as written, and keep the neutral tone. Results are cached in the browser per language.
3. **Audio:** `POST /api/speech` turns the text into an MP3 with gTTS: English with an Indian accent (`tld="co.in"`) and Hindi (`hi`). Punjabi was tried and removed, because machine translation into Punjabi was less reliable. gTTS normally fetches about 100 characters at a time from Google, one after another (~30 s for a summary). LegalLens speaks each sentence in parallel and joins the MP3 parts in order, which brings it down to about **3–6 s**.
4. The MP3 is returned with `Cache-Control: no-store` and played from memory (`blob:` URL); nothing is saved on the server.

Translations are machine translations. The English brief and the original document stay the reference, and the page says so.

## Testing

### Automated tests

```bash
pytest --cov           # 154 backend tests, ~99% coverage (CI fails below 95%)
npm test               # 37 frontend unit tests (Node's built-in runner, no dependencies)
ruff check .           # lint, including bandit security rules
ruff format --check .  # formatting
```

All tests use mock or fake LLM clients and make **no network calls**. They cover:
- PDF validation and grounding
- **Salary maths:** tax slabs, the 87A rebate, marginal relief, PF, unverified amounts being left out
- **Amount parsing:** `6,00,000`, `1.5 lakh`, `12 LPA`, `25k`
- BM25 chunking and retrieval
- The comparison table
- **Evidence highlighting:** quote matching across line breaks, curly quotes and dashes, with page correction (every quote in the sample brief is found)
- **Translation and audio:** English needs no AI call, mock and Groq translations, a fake gTTS (no network), parallel speech joined in the right order, the audio switch
- **Every endpoint,** including that the sample endpoints never call the AI
- Rate limits, Swagger and its CSP
- **The Groq client:** JSON mode, the repair retry, error messages

GitHub Actions runs the same checks on every push (`.github/workflows/ci.yml`).

### Test documents

`samples/test_documents/` holds fictional PDFs that exercise every feature and error state. Regenerate them with `python -m scripts.make_test_documents`.

| File | What it is | Tests |
|---|---|---|
| `01_job_offer_full_salary.pdf` | Data Analyst offer, full salary table, CTC ₹18,40,032 | Brief, salary with income tax above zero, comparison |
| `02_internship_offer_stipend.pdf` | 6-month remote internship, ₹30,000/month stipend | Internship detection, stipend-only salary, chat |
| `03_campus_placement_offer.pdf` | Campus offer with a pre-joining internship, CTC ₹13,60,860 | Campus detection, salary from a full breakdown |
| `04_job_offer_ctc_only_strict_terms.pdf` | CTC ₹6,50,000 only, a missing Annexure B, a 36-month bond, deposit of original certificates, a 24-month worldwide non-compete | Salary from CTC only, clauses to review, missing information, chat |
| `05_not_employment_rental_agreement.pdf` | A flat rental agreement | Declined as not an employment document (live mode) |
| `06_scanned_image_only.pdf` | Pages saved as images, like a phone scan | 422: no readable text |
| `07_too_many_pages.pdf` | 12 pages | 413: over the 10-page limit |
| `08_password_protected.pdf` | Locked with the test password `test123` | 400: password-protected |
| `09_not_a_pdf.txt` | Plain text | 400: "Please upload a PDF file" |
| `10_startup_offer_monthly_esop.pdf` | Start-up offer: salary stated **per month**, 2,000 ESOPs, joining bonus with claw-back, relocation | Monthly amounts annualised; ESOPs left out as "type of pay unclear"; one-time payments |
| `11_summer_internship_deposit_ppo.pdf` | 3-month internship, ₹15,000/month, **refundable deposit paid by the intern**, conditional PPO | Internship detection, stipend estimate, an unusual clause to review |
| `12_campus_letter_of_intent_lpa.pdf` | Campus **Letter of Intent** ("not an offer of employment"), CTC "INR 4.5 LPA", bond "INR 1 lakh", joining date not stated | "LPA" and "lakh" amounts, missing information |
| `13_bpo_appointment_night_shift.pdf` | BPO appointment: **₹** amounts per month, night shifts, variable incentive, salary deducted for notice shortfall | "₹" amounts, variable pay kept out of monthly pay |
| `14_senior_offer_high_tax.pdf` | Senior offer, CTC ₹42,00,000 with full breakdown | Income tax in the **30% slab** |
| `15_not_employment_business_nda.pdf` | A business NDA between two companies | Declined as not an employment document (live mode) |
| `16_long_agreement_near_limits.pdf` | 6 pages, ~14,600 characters of clauses and policies | Chunking and retrieval on a long document |

**Expected salary results** (computed by `app/salary.py` from the amounts in each document):

| File | Basis | Annual CTC | Income tax / year | In-hand / month |
|---|---|---|---|---|
| 01 | Full breakdown | ₹18,40,032 | ₹99,372 | **₹1,10,319** |
| 02 | Stipend | — | — | **₹30,000** (before any TDS) |
| 03 | Full breakdown | ₹13,60,860 | ₹0 (87A rebate) | **₹88,800** + ₹25,000/month internship stipend |
| 04 | CTC only | ₹6,50,000 | ₹0 | **₹53,967** (PF not stated; breakdown missing) |
| 10 | Monthly breakdown | ₹13,39,200 | ₹0 (87A rebate) | **₹98,200** + ₹1,30,000 one-time; ESOPs not used |
| 11 | Stipend | — | — | **₹15,000** |
| 12 | CTC only ("4.5 LPA") | ₹4,50,000 | ₹0 | **₹37,300** + ₹15,000/month training stipend |
| 13 | Monthly salary + allowance | ₹3,24,000 | ₹0 | **₹23,800** (PF and ESI amounts not stated, so real pay is lower) |
| 14 | Full breakdown | ₹42,00,000 | ₹6,53,640 | **₹2,26,030** |

**Live check (Groq, 28 Nov 2026):**
- **01 (brief):** a real brief with 19/19 sources verified, no banned words, and the referenced-but-missing data protection policy flagged.
- **02 (salary):** detected as an internship, ₹30,000 stipend.
- **01 vs 04 (comparison):** 15 rows, 24/24 sources verified, in-hand ₹1,10,319 vs ₹53,967, matching the table above.
- **04 (chat):** a correct answer with a verified quote.
- **05 (rental agreement):** declined.

**Demo tips:**
- **Rate limit:** Groq's free tier limits requests per minute, so leave a few seconds between AI actions, especially before a comparison (2 calls). If the limit is hit, the app shows "The AI service is busy right now".
- **Backup:** keep mock mode ready in case the internet or the AI service is unavailable. Audio always needs internet (gTTS).
- **Audio check (28 Nov 2026):** English and Hindi audio for the sample brief were generated in 3–6 s each.

## API

Interactive docs: **`/docs`** (Swagger UI) · schema: `/openapi.json` · set `ENABLE_DOCS=false` to turn them off.

| Method | Path | Body | Description |
|---|---|---|---|
| `GET` | `/api/health` | — | `{"status": "ok"}` |
| `GET` | `/api/config` | — | Limits and AI mode |
| `POST` | `/api/brief` | `file` | The four-tab brief |
| `POST` | `/api/salary` | `file` | Verified pay facts + in-hand estimate |
| `POST` | `/api/compare` | `file_a`, `file_b` | Side-by-side comparison |
| `POST` | `/api/chat` | `file`, `question` (≤ 500 chars) | Answer with verified citations |
| `POST` | `/api/brief/sample`, `/api/salary/sample`, `/api/compare/sample` | — | Fictional samples. **Never call the AI.** |
| `POST` | `/api/chat/sample` | `question` | Ask about the fictional agreement. **Never calls the AI.** |
| `POST` | `/api/translate` | JSON `language` (`en`/`hi`), `summary`, `key_points` | The summary in that language (English: no AI call) |
| `POST` | `/api/speech` | JSON `language`, `text` (≤ 4,000 chars) | MP3 audio (`audio/mpeg`) made with gTTS |

**Rate limits** per IP, per 10 minutes: 5 briefs · 5 salary or comparison requests (shared) · 20 chat questions · 20 translation or audio requests (shared).

**Errors** always look like `{"detail": "<friendly message>"}`:

| Status | Meaning |
|---|---|
| 400 | Bad input |
| 411 | No upload size |
| 413 | Over a limit |
| 422 | Scanned or non-employment document |
| 429 | Rate limit reached |
| 502 | The AI is busy or failed |
| 502 | The audio service (Google text-to-speech) is unavailable |
| 503 | Live mode without a key, audio turned off, or a sample is unavailable |

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.12, **FastAPI**, Uvicorn |
| PDF | **PyMuPDF** |
| AI | **Groq** (`openai/gpt-oss-120b`, configurable), JSON mode, low temperature |
| Validation | **Pydantic v2**, pydantic-settings |
| Retrieval | BM25 in pure Python (no vector database needed for documents of 10 pages or fewer) |
| Speech | **gTTS** (Google text-to-speech), parallel per sentence |
| Frontend | HTML, CSS, vanilla JS (ES modules, no build step) |
| Quality | pytest, Node's test runner, **ruff**, GitHub Actions CI |

No database, no user accounts, no frontend framework.

## Project structure

```
app/
  main.py           App factory: Swagger /docs, routes, static frontend, error handlers
  middleware.py     Early upload-size check, gzip, security headers (separate CSP for /docs)
  api.py            HTTP routes (orchestration only)
  config.py         Settings and limits, defined once
  schemas.py        Brief models (LLM output vs. verified API response)
  offer_facts.py    Offer facts + pay components; quote and amount verification
  salary.py         CTC → in-hand calculator (pure Python, TaxRules)
  compare.py        Side-by-side comparison rows, Indian number formatting
  chat.py           Chunking, BM25 retrieval, chat answer models
  listen.py         Translation request/response models, gTTS speech (parallel per sentence)
  prompts.py        System prompts (brief, facts, chat), delimiting, repair prompt
  llm_client.py     Mock and Groq versions of each AI task (shared client, one repair retry)
  grounding.py      Quote normalisation and verification
  pipeline.py       AI step → check → ground → calculate → response, per feature
  pdf_extractor.py  PDF validation and page-by-page extraction
  rate_limit.py     In-memory per-IP sliding-window limiters
  errors.py         User-facing error types → HTTP status
static/
  index.html · styles.css
  js/  main.js (wiring) · api.js · dom.js · tabs.js · toast.js
       brief.js · offers.js · highlight.js (pure helpers, unit-tested)
       evidence.js (evidence view dialog)
       listen-text.js (pure helpers) · render.js · action-plan.js · source.js · salary.js · chat.js
       compare.js · listen.js
samples/
  sample_agreement.pdf · sample_campus_offer.pdf      fictional demo documents
  sample_brief.json · mock_*.json                     demo brief, mock AI outputs and translations
  test_documents/                                     fictional PDFs for manual testing
scripts/
  make_sample_pdf.py · make_sample_brief.py · make_test_documents.py
tests/
  test_*.py (pytest, offline) · js/*.test.js (Node)
.github/workflows/ci.yml                              lint + tests on every push
```

## Security & privacy

- **Nothing is saved.** No database; uploads and questions are processed in memory and discarded.
- **No document text or questions in logs,** only counts, sizes and timings.
- **Secrets stay on the server.** `GROQ_API_KEY` is read from the environment, and `.env` is gitignored.
- **Limits before any AI call** (size, pages, characters, question length) and per-IP rate limits for each feature.
- **Safe rendering** with `textContent`; the evidence highlight is a `<mark>` element built in the DOM, never an HTML string. Page text is returned only to the user's own browser for the evidence view and is never stored or logged. A strict Content-Security-Policy (`default-src 'self'`) covers the app; only `/docs` may load Swagger's CDN assets.
- **Prompt-injection defences:** delimited document text, a "treat as data" rule in every prompt, strict output schemas, and server-side verification of every quote.
- **Audio privacy:** only the short summary text goes to Google's text-to-speech service; the document never does. The page says so next to the Play button, and `ENABLE_TTS=false` turns audio off.

## Limitations

- Text-based PDFs only (no OCR). English only.
- Up to 5 MB, 10 pages and 18,000 characters per document.
- **The salary estimate is approximate:**
  - It uses one tax regime with standard assumptions.
  - It ignores surcharge and personal deductions.
  - It assumes professional tax of ₹2,400.
  - Tax slabs change; update `TaxRules` when they do.
- **BM25 matches words, not meaning,** so a question phrased very differently from the document may retrieve the wrong passage. Embedding search (for example LangChain + FAISS) is a possible upgrade.
- **Translations are machine-made.** Hindi text may read slightly unnaturally; the English brief is the reference.
- **AI can make mistakes.** Verification confirms that quotes exist, not that explanations are correct.
- **Rate limits are kept in memory:** they apply per server instance and reset on restart.

## License

[MIT](LICENSE)
