"""HTTP middleware: early upload-size rejection, response compression and security headers."""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse

from app.config import Settings

# Upload endpoints and how many PDFs each accepts (the size check allows one full file per PDF).
UPLOAD_PATHS = {"/api/brief": 1, "/api/salary": 1, "/api/chat": 1, "/api/compare": 2}
DOCS_PATHS = {"/docs", "/docs/oauth2-redirect"}
# Allowance for multipart boundaries and headers around the file itself.
MULTIPART_OVERHEAD_BYTES = 64 * 1024

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; media-src 'self' blob:; "
        "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    ),
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

# Swagger UI (/docs only) loads its script and styles from jsDelivr and starts with a small inline script,
# so that one page gets a slightly wider policy. Every other response keeps the strict one above.
DOCS_CSP = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' https://cdn.jsdelivr.net; img-src 'self' data: https://fastapi.tiangolo.com; "
    "object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
)

CallNext = Callable[[Request], Awaitable[Response]]


def upload_size_error(content_length: str | None, settings: Settings, files: int = 1) -> JSONResponse | None:
    """Reject uploads by their declared size before the body is read or buffered."""
    if content_length is None:
        return JSONResponse(status_code=411, content={"detail": "The upload size could not be determined."})
    if not content_length.isdigit():
        return JSONResponse(status_code=400, content={"detail": "Invalid upload request."})
    if int(content_length) > files * settings.max_file_bytes + MULTIPART_OVERHEAD_BYTES:
        return JSONResponse(status_code=413, content={"detail": f"The file is larger than {settings.max_file_mb} MB."})
    return None


def register_middleware(app: FastAPI, settings: Settings) -> None:
    """Install middleware. The last one registered runs first (outermost)."""
    app.add_middleware(GZipMiddleware, minimum_size=1024)

    @app.middleware("http")
    async def limit_upload_size(request: Request, call_next: CallNext) -> Response:
        files = UPLOAD_PATHS.get(request.url.path)
        if request.method == "POST" and files:
            error = upload_size_error(request.headers.get("content-length"), settings, files)
            if error is not None:
                return error
        return await call_next(request)

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next: CallNext) -> Response:
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        if request.url.path in DOCS_PATHS:
            response.headers["Content-Security-Policy"] = DOCS_CSP
        if not request.url.path.startswith("/api/"):
            # Frontend files: the browser must re-check them on every load (a cheap 304 via ETag), so an updated
            # index.html is never paired with an old cached main.js.
            response.headers.setdefault("Cache-Control", "no-cache")
        return response
