"""Phase 3: login and roles (B4)."""

import re

import pytest
from sqlmodel import Session, select

from app.auth.service import (
    MAX_FAILS_PER_IP,
    MAX_FAILS_PER_USERNAME,
    AuthError,
    AuthService,
    LoginRateLimited,
    token_hash,
)
from app.models import User, UserSession
from tests.conftest import PASSWORDS, TEST_BASE_URL, login

XRW = {"X-Requested-With": "XMLHttpRequest"}


def users(engine) -> dict[str, str]:
    with Session(engine) as db:
        return {u.username: u.role for u in db.exec(select(User)).all()}


def sessions(engine) -> list[UserSession]:
    with Session(engine) as db:
        return db.exec(select(UserSession)).all()


@pytest.fixture
def auth(engine, cfg, clock):
    svc = AuthService(engine, cfg, clock)
    svc.seed_users()
    return svc


# --- seeding ---------------------------------------------------------------


def test_seed_creates_both_accounts_once(engine, cfg, clock):
    svc = AuthService(engine, cfg, clock)
    assert svc.seed_users() == ["operator", "koordinator"]
    assert users(engine) == {"operator": "operator", "koordinator": "coordinator"}

    # A second start with a different password doesn't overwrite the account.
    changed = cfg.model_copy(update={"seed_operator_password": None})
    assert AuthService(engine, changed, clock).seed_users() == []
    svc.login("operator", PASSWORDS["operator"], "1.1.1.1")


def test_seed_skips_account_without_password(engine, cfg, clock):
    cfg = cfg.model_copy(update={"seed_coordinator_password": None})
    assert AuthService(engine, cfg, clock).seed_users() == ["operator"]


def test_short_seed_password_rejected():
    from pydantic import ValidationError

    from app.config import Settings

    with pytest.raises(ValidationError):
        Settings(_env_file=None, app_secret="s" * 40, seed_operator_password="short")
    assert Settings(_env_file=None, app_secret="s" * 40, seed_operator_password="").seed_operator_password is None


def test_reseed_resets_password_and_ends_sessions(auth, engine):
    auth.login("operator", PASSWORDS["operator"], "1.1.1.1")
    with Session(engine) as db:
        user = db.exec(select(User).where(User.username == "operator")).one()
        user.password_hash = auth.hasher.hash("something-else")
        db.add(user)
        db.commit()
    assert auth.reseed() == ["operator", "koordinator"]
    assert sessions(engine) == []
    auth.login("operator", PASSWORDS["operator"], "1.1.1.1")


# --- service: passwords, rate limit, sessions --------------------------------


def test_password_stored_as_argon2_hash(auth, engine):
    with Session(engine) as db:
        h = db.exec(select(User.password_hash).where(User.username == "operator")).one()
    assert h.startswith("$argon2") and PASSWORDS["operator"] not in h


def test_session_row_holds_only_the_token_hash(auth, engine):
    _, token = auth.login("operator", PASSWORDS["operator"], "1.1.1.1")
    [row] = sessions(engine)
    assert row.id == token_hash(token) and row.id != token


def test_username_limit_then_window_expires(auth, clock):
    for _ in range(MAX_FAILS_PER_USERNAME):
        with pytest.raises(AuthError):
            auth.login("operator", "wrong", "1.1.1.1")
    # Over the limit even with the right password.
    with pytest.raises(LoginRateLimited) as exc:
        auth.login("operator", PASSWORDS["operator"], "1.1.1.1")
    assert 0 < exc.value.retry_after_s <= 15 * 60 + 1
    # Another username from the same IP still works.
    auth.login("koordinator", PASSWORDS["koordinator"], "1.1.1.1")

    clock.advance(minutes=15, seconds=1)
    auth.login("operator", PASSWORDS["operator"], "1.1.1.1")


def test_ip_limit(auth):
    for i in range(MAX_FAILS_PER_IP):
        with pytest.raises(AuthError):
            auth.login(f"nobody{i}", "wrong", "9.9.9.9")
    with pytest.raises(LoginRateLimited):
        auth.login("operator", PASSWORDS["operator"], "9.9.9.9")
    auth.login("operator", PASSWORDS["operator"], "8.8.8.8")


def test_success_clears_username_failures(auth):
    for _ in range(MAX_FAILS_PER_USERNAME - 1):
        with pytest.raises(AuthError):
            auth.login("operator", "wrong", "1.1.1.1")
    auth.login("operator", PASSWORDS["operator"], "1.1.1.1")
    for _ in range(MAX_FAILS_PER_USERNAME - 1):
        with pytest.raises(AuthError):
            auth.login("operator", "wrong", "1.1.1.1")
    auth.login("operator", PASSWORDS["operator"], "1.1.1.1")


def test_session_expires(auth, clock, engine):
    _, token = auth.login("operator", PASSWORDS["operator"], "1.1.1.1")
    assert auth.user_for_token(token).role == "operator"
    clock.advance(hours=auth.settings.session_ttl_hours, seconds=1)
    assert auth.user_for_token(token) is None
    assert sessions(engine) == []  # the expired row is removed


# --- HTTP ------------------------------------------------------------------


def test_login_sets_cookie_and_me(client):
    r = login(client)
    assert r.json() == {"username": "operator", "display_name": "Operator", "role": "operator"}
    cookie = r.headers["set-cookie"].lower()
    for part in ("session=", "httponly", "secure", "samesite=lax", "path=/", "max-age=43200"):
        assert part in cookie
    assert client.get("/api/auth/me").json()["role"] == "operator"


def test_wrong_password_and_unknown_user_look_the_same(client):
    a = client.post("/api/auth/login", json={"username": "operator", "password": "nope"}, headers=XRW)
    b = client.post("/api/auth/login", json={"username": "ghost", "password": "nope"}, headers=XRW)
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json() == {"detail": "Wrong username or password"}
    assert "set-cookie" not in a.headers


def test_http_rate_limit_returns_429(client):
    for _ in range(MAX_FAILS_PER_USERNAME):
        client.post("/api/auth/login", json={"username": "operator", "password": "nope"}, headers=XRW)
    r = client.post("/api/auth/login", json={"username": "operator", "password": PASSWORDS["operator"]},
                    headers=XRW)
    assert r.status_code == 429 and int(r.headers["retry-after"]) > 0


def test_logout_ends_session(client):
    login(client)
    token = client.cookies.get("session")
    assert client.post("/api/auth/logout").status_code == 204
    assert sessions(client.app.state.engine) == []
    # Even replaying the old cookie is refused.
    client.cookies.set("session", token)
    assert client.get("/api/auth/me").status_code == 401
    # Logging out without a session is fine.
    assert client.post("/api/auth/logout").status_code == 204


def test_post_without_x_requested_with_refused(client):
    login(client)
    del client.headers["X-Requested-With"]
    assert client.get("/api/auth/me").status_code == 200
    r = client.post("/api/auth/logout")
    assert r.status_code == 403 and "X-Requested-With" in r.json()["detail"]
    r = client.post("/api/auth/login", json={"username": "operator", "password": PASSWORDS["operator"]})
    assert r.status_code == 403


def test_every_api_route_needs_a_session(client):
    # The OpenAPI schema lists every route, including those of included routers.
    checked = 0
    for path, ops in client.app.openapi()["paths"].items():
        if not path.startswith("/api") or path in ("/api/auth/login", "/api/auth/logout",
                                                   "/api/auth/demo", "/api/auth/demo-login"):
            # login (and demo login, 404 unless DEMO_LOGIN) is the way in;
            # logout works without a session (204)
            continue
        url = re.sub(r"\{[^}]+\}", "1", path)
        for method in ops:
            r = client.request(method.upper(), url, headers=XRW)
            assert r.status_code == 401, f"{method} {path} -> {r.status_code}"
            checked += 1
    assert checked >= 6


def test_coordinator_cannot_simulate(client):
    login(client, "koordinator")
    r = client.post("/api/simulation", json={"kind": "level_change", "code": "KRA"})
    assert r.status_code == 403
    assert client.get("/api/simulation/candidates").status_code == 403
    assert client.get("/api/events").status_code == 200
    assert client.get("/api/health").status_code == 200


# --- demo login (DEMO_LOGIN=true) ------------------------------------------------------------


def _demo_client(settings, on: bool):
    from fastapi.testclient import TestClient

    from app.main import create_app

    c = TestClient(create_app(settings.model_copy(update={"demo_login": on})), base_url=TEST_BASE_URL)
    c.headers["X-Requested-With"] = "XMLHttpRequest"
    return c


def test_demo_login_is_off_by_default(client):
    client.headers["X-Requested-With"] = "XMLHttpRequest"
    assert client.get("/api/auth/demo").json() == {"enabled": False}
    assert client.post("/api/auth/demo-login", json={"role": "operator"}).status_code == 404
    assert client.get("/api/auth/me").status_code == 401


def test_demo_login_and_role_switch(settings):
    with _demo_client(settings, True) as c:
        assert c.get("/api/auth/demo").json() == {"enabled": True}
        r = c.post("/api/auth/demo-login", json={"role": "operator"})
        assert r.status_code == 200 and r.json()["role"] == "operator"
        old = c.cookies.get("session")
        assert c.get("/api/auth/me").json()["role"] == "operator"

        r = c.post("/api/auth/demo-login", json={"role": "coordinator"})  # switch
        assert r.json()["role"] == "coordinator"
        assert c.get("/api/auth/me").json()["role"] == "coordinator"
        assert c.post("/api/simulation", json={"kind": "level_change", "code": "KRA"}).status_code == 403

        c.cookies.set("session", old)  # the operator session was ended by the switch
        assert c.get("/api/auth/me").status_code == 401


def test_demo_login_rejects_unknown_role_and_needs_the_header(settings):
    with _demo_client(settings, True) as c:
        assert c.post("/api/auth/demo-login", json={"role": "admin"}).status_code == 422
        del c.headers["X-Requested-With"]
        assert c.post("/api/auth/demo-login", json={"role": "operator"}).status_code == 403
