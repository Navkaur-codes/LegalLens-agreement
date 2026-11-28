"""FastAPI app factory: routes, static frontend, middleware and error handling."""

import logging
import mimetypes

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import router
from app.config import STATIC_DIR, Settings, get_settings
from app.errors import LegalLensError
from app.middleware import register_middleware
from app.rate_limit import RateLimiter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("legallens")

# ES modules must be served with a JavaScript MIME type; some OS registries map ".js" incorrectly.
mimetypes.add_type("text/javascript", ".js")


API_DESCRIPTION = """
LegalLens explains Indian offer letters, internship offers, campus placement offers and employment
agreements in plain language. Built as the final project of a *Gen AI with Python* training.

* Every quote the AI cites is **checked on the server** against the PDF (`verified` is never set by the AI).
* Salary estimates: the AI only **extracts** amounts; Python does all the arithmetic.
* Documents are processed in memory and never stored.
* The `/sample` endpoints use fictional documents and never call the AI.

LegalLens provides general legal information, not legal advice.
"""

OPENAPI_TAGS = [
    {"name": "Status", "description": "Health and limits."},
    {"name": "Brief", "description": "The plain-language brief (four tabs)."},
    {"name": "Salary", "description": "CTC to estimated monthly in-hand pay."},
    {"name": "Compare", "description": "Compare two offer letters side by side."},
    {"name": "Chat", "description": "Ask a question about your document, answered with verified quotes."},
    {"name": "Listen", "description": "The summary in English or Hindi, and as audio (gTTS)."},
]

VALIDATION_MESSAGES = {
    "/api/compare": "Please choose two PDF files to compare.",
    "/api/chat": "Please choose a PDF file and type a question.",
    "/api/chat/sample": "Please type a question.",
    "/api/translate": "Please choose English or Hindi, and send a summary of at most 2,000 characters.",
    "/api/speech": "Please choose English or Hindi, and send text of at most 4,000 characters.",
}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title="LegalLens API",
        version="2.0.0",
        description=API_DESCRIPTION,
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs" if settings.enable_docs else None,
        openapi_url="/openapi.json" if settings.enable_docs else None,
        redoc_url=None,
    )
    window = settings.rate_limit_window_s
    app.state.rate_limiter = RateLimiter(settings.rate_limit_requests, window)
    app.state.tool_rate_limiter = RateLimiter(
        settings.tool_rate_limit_requests, window, noun="salary or comparison requests"
    )
    app.state.chat_rate_limiter = RateLimiter(settings.chat_rate_limit_requests, window, noun="questions")
    app.state.listen_rate_limiter = RateLimiter(
        settings.listen_rate_limit_requests, window, noun="translation or audio requests"
    )
    register_middleware(app, settings)
    logger.info("LLM mode: %s", settings.llm_mode)

    @app.exception_handler(LegalLensError)
    async def handle_app_error(request: Request, exc: LegalLensError) -> JSONResponse:
        logger.info("request failed status=%d error=%s", exc.status_code, type(exc).__name__)
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    @app.exception_handler(RequestValidationError)
    async def handle_bad_request(request: Request, exc: RequestValidationError) -> JSONResponse:
        message = VALIDATION_MESSAGES.get(request.url.path, "Please choose a PDF file to upload.")
        return JSONResponse(status_code=400, content={"detail": message})

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unexpected error")
        return JSONResponse(status_code=500, content={"detail": "Something went wrong. Please try again."})

    app.include_router(router)
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
    return app


app = create_app()
