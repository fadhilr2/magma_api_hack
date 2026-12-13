"""C8: security headers on every response (app/security_headers.py), in place of Caddy."""

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import TEST_BASE_URL


def test_api_response_has_security_headers(client):
    r = client.get("/api/health")  # 401 without a session: headers still set
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "same-origin"
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["strict-transport-security"] == "max-age=31536000"


def test_receipt_page_keeps_its_own_headers(client):
    r = client.get("/r/not-a-real-code")
    assert r.status_code == 404
    assert r.headers["referrer-policy"] == "no-referrer"
    assert "form-action 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-frame-options"] == "DENY"


def test_no_hsts_on_plain_http_hosts(settings):
    plain = settings.model_copy(update={"session_cookie_secure": False})
    with TestClient(create_app(plain), base_url=TEST_BASE_URL) as c:
        r = c.get("/api/health")
    assert "strict-transport-security" not in r.headers
    assert r.headers["x-content-type-options"] == "nosniff"
