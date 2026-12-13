"""Security headers on every response (C8), in place of the Caddy layer of docs/backend_architecture.md §17.

Railway terminates HTTPS itself, so the app adds what Caddy would have. A route's
own value wins: the receipt page keeps ``Referrer-Policy: no-referrer`` and its CSP.
"""

from fastapi import FastAPI, Request

BASE = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "X-Frame-Options": "DENY",
}
HSTS = ("Strict-Transport-Security", "max-age=31536000")


def install(app: FastAPI, https: bool) -> None:
    """Add the headers. ``https`` turns on HSTS (off for plain-HTTP hosts)."""
    headers = dict(BASE)
    if https:
        headers[HSTS[0]] = HSTS[1]

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        for name, value in headers.items():
            response.headers.setdefault(name, value)
        return response
