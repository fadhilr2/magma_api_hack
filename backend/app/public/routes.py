"""Public receipt page for villages (F6; docs/backend_architecture.md §10, §13).

``GET /r/{code}`` shows one village's message (no login, no JavaScript) and
records the first open. ``POST /r/{code}`` records "Diterima" once. The form
carries a CSRF token tied to the code; both routes are rate-limited per IP.
The code is the only key: a page never shows another village's data.
"""

import hashlib
import hmac
import re
import time
from collections import deque
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlmodel import Session

from app.models import Draft
from app.timeutil import as_utc, format_local

router = APIRouter(include_in_schema=False)
templates = Jinja2Templates(directory=Path(__file__).resolve().parent / "templates")  # autoescape on

CODE_RE = re.compile(r"[A-Za-z0-9_-]{8,32}")  # token_urlsafe alphabet
NOTE_MAX = 200
GET_LIMIT = 60  # per IP per minute
POST_LIMIT = 10
WINDOW_S = 60.0
HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",  # the code is in the URL
    "X-Robots-Tag": "noindex, nofollow",
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'",
}


class RateLimiter:
    """Sliding window per (IP, kind), in memory (the app runs one worker)."""

    MAX_KEYS = 10_000

    def __init__(self, now: Callable[[], float] = time.monotonic):
        self._now = now
        self._hits: dict[tuple[str, str], deque[float]] = {}

    def allow(self, ip: str, kind: str, limit: int) -> bool:
        now = self._now()
        if len(self._hits) > self.MAX_KEYS:  # drop idle keys so memory stays bounded
            self._hits = {k: q for k, q in self._hits.items() if q and now - q[-1] < WINDOW_S}
        q = self._hits.setdefault((ip, kind), deque())
        while q and now - q[0] >= WINDOW_S:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


def _valid_code(code: str) -> bool:
    return CODE_RE.fullmatch(code) is not None


def csrf_token(secret: str, code: str) -> str:
    return hmac.new(secret.encode(), f"receipt:{code}".encode(), hashlib.sha256).hexdigest()


def _page(request: Request, name: str, status: int = 200, **ctx) -> HTMLResponse:
    return templates.TemplateResponse(request, name, ctx, status_code=status, headers=HEADERS)


def _message(request: Request, status: int, title: str, text: str) -> HTMLResponse:
    return _page(request, "message.html", status, title=title, text=text)


def _limited(request: Request, kind: str, limit: int) -> bool:
    ip = request.client.host if request.client else "unknown"
    return not request.app.state.receipt_limiter.allow(ip, kind, limit)


def _receipt_page(request: Request, row, status: int = 200, notice: str | None = None) -> HTMLResponse:
    with Session(request.app.state.engine) as db:
        draft = db.get(Draft, row.draft_id)
        tz = (draft.locked_json.get("timezone") if draft else None) or request.app.state.settings.tz_display
    secret = request.app.state.settings.app_secret.get_secret_value()
    return _page(
        request, "receipt.html", status,
        village_name=row.village_name,
        body=row.body,
        sent_label=format_local(as_utc(row.sent_at), tz),
        confirmed_label=format_local(as_utc(row.confirmed_at), tz) if row.confirmed_at else None,
        csrf=csrf_token(secret, row.code),
        note_max=NOTE_MAX,
        notice=notice,
    )


def _not_found(request: Request) -> HTMLResponse:
    return _message(request, 404, "Tautan tidak ditemukan",
                    "Periksa kembali tautan yang Anda terima, atau hubungi BPBD.")


def _too_many(request: Request) -> HTMLResponse:
    return _message(request, 429, "Terlalu banyak permintaan", "Tunggu satu menit, lalu coba lagi.")


@router.get("/r/{code}", response_class=HTMLResponse)
def receipt_page(request: Request, code: str) -> HTMLResponse:
    if _limited(request, "get", GET_LIMIT):
        return _too_many(request)
    row = request.app.state.receipts.open(code) if _valid_code(code) else None
    if row is None:
        return _not_found(request)
    return _receipt_page(request, row)


@router.post("/r/{code}", response_class=HTMLResponse)
def confirm_receipt(
    request: Request,
    code: str,
    csrf: Annotated[str, Form()] = "",
    note: Annotated[str, Form()] = "",
) -> HTMLResponse:
    if _limited(request, "post", POST_LIMIT):
        return _too_many(request)
    receipts = request.app.state.receipts
    if not _valid_code(code) or receipts.find(code) is None:
        return _not_found(request)
    secret = request.app.state.settings.app_secret.get_secret_value()
    if not hmac.compare_digest(csrf, csrf_token(secret, code)):
        return _message(request, 403, "Formulir tidak sah",
                        "Buka kembali tautan dari pesan BPBD, lalu tekan Diterima.")
    result = receipts.confirm(code, note[:NOTE_MAX])
    notice = "Sudah dikonfirmasi sebelumnya; tidak ada yang diubah." if result.already \
        else "Terima kasih, penerimaan pesan sudah dikonfirmasi."
    return _receipt_page(request, result.row, notice=notice)
