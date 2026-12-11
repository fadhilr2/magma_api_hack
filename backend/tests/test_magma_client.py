"""Phase 1 (B1): MAGMA client. All MAGMA traffic is mocked with respx."""

import asyncio
import logging
from datetime import UTC, datetime, timedelta

import httpx
import pytest
import respx
from sqlmodel import Session

from app.db import create_tables, make_engine
from app.magma.client import MagmaClient
from app.magma.errors import (
    MagmaAuthError,
    MagmaBudgetExceeded,
    MagmaNotFound,
    MagmaRateLimited,
    MagmaUnavailable,
)
from app.magma.ratelimit import HARD_CAP, PRIORITY_CAP
from app.models import MagmaToken, MagmaUsage
from tests.conftest import load_fixture

BASE = "https://magma.test/data"
LOGIN = f"{BASE}/api/login/stakeholder"
VLIST = f"{BASE}/api/v2/volcano/list"
SECRET = "very-secret-key-value"
TOKEN = "issued-token-abc"


class FakeClock:
    def __init__(self):
        self.now = datetime(2026, 12, 11, 3, 0, tzinfo=UTC)

    def __call__(self):
        return self.now

    def advance(self, **kw):
        self.now += timedelta(**kw)

    async def sleep(self, seconds: float):
        self.advance(seconds=seconds)


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def cfg(settings):
    return settings.model_copy(
        update={"magma_base_url": BASE, "magma_app_id": "11111111-2222-3333-4444-555555555555",
                "magma_secret_key": __import__("pydantic").SecretStr(SECRET)}
    )


@pytest.fixture
def engine(cfg):
    e = make_engine(cfg)
    create_tables(e)
    yield e
    e.dispose()


def make_client(cfg, engine, clock):
    http = httpx.AsyncClient(base_url=cfg.magma_base_url)
    return MagmaClient(cfg, engine, http=http, clock=clock, sleep=clock.sleep)


def login_ok():
    return httpx.Response(200, json={"token": TOKEN, "type": "Bearer", "days_remaining": 600,
                                     "expired_at": "2028-04-09 00:00:00"})


VOLCANOES = load_fixture("volcano_list__200.json")


# --- token store -----------------------------------------------------------


@respx.mock
async def test_logs_in_once_and_sends_bearer(cfg, engine, clock):
    login = respx.post(LOGIN).mock(return_value=login_ok())
    vlist = respx.get(VLIST).mock(return_value=httpx.Response(200, json=VOLCANOES))
    c = make_client(cfg, engine, clock)
    await c.get("volcano/list")
    await c.get("volcano/list")
    assert login.call_count == 1
    assert vlist.calls[0].request.headers["Authorization"] == f"Bearer {TOKEN}"


@respx.mock
async def test_token_reused_after_restart_and_stored_encrypted(cfg, engine, clock):
    login = respx.post(LOGIN).mock(return_value=login_ok())
    respx.get(VLIST).mock(return_value=httpx.Response(200, json=VOLCANOES))
    await make_client(cfg, engine, clock).get("volcano/list")
    clock.advance(hours=3)
    await make_client(cfg, engine, clock).get("volcano/list")  # "restart": new client, same DB
    assert login.call_count == 1
    with Session(engine) as s:
        row = s.get(MagmaToken, 1)
    assert row.token_enc and TOKEN not in row.token_enc


@respx.mock
async def test_changed_app_secret_ignores_stored_token(cfg, engine, clock):
    login = respx.post(LOGIN).mock(return_value=login_ok())
    respx.get(VLIST).mock(return_value=httpx.Response(200, json=VOLCANOES))
    await make_client(cfg, engine, clock).get("volcano/list")
    clock.advance(hours=2)
    other = cfg.model_copy(update={"app_secret": __import__("pydantic").SecretStr("y" * 48)})
    await make_client(other, engine, clock).get("volcano/list")
    assert login.call_count == 2


@respx.mock
async def test_401_triggers_one_relogin_then_retry(cfg, engine, clock):
    login = respx.post(LOGIN).mock(return_value=login_ok())
    respx.get(VLIST).mock(side_effect=[httpx.Response(200, json=[]),
                                       httpx.Response(401, json={"message": "Unauthenticated"}),
                                       httpx.Response(200, json=VOLCANOES)])
    c = make_client(cfg, engine, clock)
    await c.get("volcano/list")
    clock.advance(hours=2)  # past the 1-login-per-hour guard
    r = await c.get("volcano/list")
    assert login.call_count == 2
    assert len(r.data) == len(VOLCANOES)


@respx.mock
async def test_no_second_login_within_an_hour(cfg, engine, clock):
    login = respx.post(LOGIN).mock(return_value=login_ok())
    respx.get(VLIST).mock(side_effect=[httpx.Response(200, json=[]),
                                       httpx.Response(401, json={"message": "Unauthenticated"})])
    c = make_client(cfg, engine, clock)
    await c.get("volcano/list")
    clock.advance(minutes=20)
    with pytest.raises(MagmaUnavailable) as exc:
        await c.get("volcano/list")
    assert login.call_count == 1
    assert exc.value.retry_at == clock.now - timedelta(minutes=20) + timedelta(hours=1)


@respx.mock
async def test_stops_after_three_failed_logins(cfg, engine, clock):
    login = respx.post(LOGIN).mock(return_value=httpx.Response(401, json={"message": "Invalid app_id or secret_key"}))
    c = make_client(cfg, engine, clock)
    for _ in range(3):
        with pytest.raises(MagmaAuthError):
            await c.get("volcano/list")
    with pytest.raises(MagmaAuthError, match="3 failed logins"):
        await c.get("volcano/list")
    assert login.call_count == 3
    clock.advance(hours=1, seconds=1)
    with pytest.raises(MagmaAuthError, match="rejected"):
        await c.get("volcano/list")
    assert login.call_count == 4


@respx.mock
async def test_login_429_blocks_until_retry_after(cfg, engine, clock):
    login = respx.post(LOGIN).mock(return_value=httpx.Response(
        429, json={"message": "Login limit reached; reuse your existing token"}, headers={"Retry-After": "1200"}))
    c = make_client(cfg, engine, clock)
    with pytest.raises(MagmaRateLimited):
        await c.get("volcano/list")
    clock.advance(minutes=10)
    with pytest.raises(MagmaRateLimited):
        await c.get("volcano/list")
    assert login.call_count == 1


async def test_missing_credentials(settings, clock):
    e = make_engine(settings)
    create_tables(e)
    c = MagmaClient(settings, e, http=httpx.AsyncClient(base_url=BASE), clock=clock, sleep=clock.sleep)
    with pytest.raises(MagmaAuthError, match="not set"):
        await c.get("volcano/list")


# --- rate limit and budget -------------------------------------------------


@respx.mock
async def test_429_pauses_all_calls(cfg, engine, clock):
    respx.post(LOGIN).mock(return_value=login_ok())
    vlist = respx.get(VLIST).mock(return_value=httpx.Response(429, headers={"Retry-After": "30"}))
    other = respx.get(f"{BASE}/api/v2/home/esdm").mock(return_value=httpx.Response(200, json={}))
    c = make_client(cfg, engine, clock)
    with pytest.raises(MagmaRateLimited):
        await c.get("volcano/list")
    with pytest.raises(MagmaRateLimited):
        await c.get("home/esdm")
    assert vlist.call_count == 1 and other.call_count == 0
    assert c.budget.used_today() == 0  # a 429 is not counted
    clock.advance(seconds=31)
    await c.get("home/esdm")
    assert other.call_count == 1


@respx.mock
async def test_bucket_limits_to_50_per_minute(cfg, engine, clock):
    respx.post(LOGIN).mock(return_value=login_ok())
    respx.get(VLIST).mock(return_value=httpx.Response(200, json=[]))
    c = make_client(cfg, engine, clock)
    start = clock.now
    for _ in range(51):
        await c.get("volcano/list")
    assert clock.now - start >= timedelta(seconds=1.1)  # the 51st call had to wait
    assert c.budget.used_today() == 51


@respx.mock
async def test_hard_cap_blocks_normal_but_not_priority(cfg, engine, clock):
    respx.post(LOGIN).mock(return_value=login_ok())
    respx.get(VLIST).mock(return_value=httpx.Response(200, json=[]))
    with Session(engine) as s:
        s.add(MagmaUsage(utc_day="2026-12-11", count=HARD_CAP))
        s.commit()
    c = make_client(cfg, engine, clock)
    with pytest.raises(MagmaBudgetExceeded):
        await c.get("volcano/list")
    await c.get("volcano/list", priority=True)
    with Session(engine) as s:
        s.get(MagmaUsage, "2026-12-11").count = PRIORITY_CAP
        s.commit()
    with pytest.raises(MagmaBudgetExceeded):
        await c.get("volcano/list", priority=True)
    clock.advance(days=1)  # new UTC day
    await c.get("volcano/list")


@respx.mock
async def test_public_endpoints_need_no_token_and_are_not_counted(cfg, engine, clock):
    login = respx.post(LOGIN).mock(return_value=login_ok())
    loc = respx.get(f"{BASE}/api/public/geohazard/my-location").mock(
        return_value=httpx.Response(200, json=load_fixture("public_geohazard_my_location__200.json")))
    c = make_client(cfg, engine, clock)
    await c.get("public/geohazard/my-location", {"lat": -7.542, "lng": 110.446})
    assert login.call_count == 0
    assert "Authorization" not in loc.calls[0].request.headers
    assert c.budget.used_today() == 0


# --- cache and errors ------------------------------------------------------


@respx.mock
async def test_cache_hit_makes_no_http_call(cfg, engine, clock):
    respx.post(LOGIN).mock(return_value=login_ok())
    vlist = respx.get(VLIST).mock(return_value=httpx.Response(200, json=VOLCANOES))
    c = make_client(cfg, engine, clock)
    a = await c.get("volcano/list", ttl=600)
    b = await c.get("volcano/list", ttl=600)
    assert vlist.call_count == 1
    assert not a.from_cache and b.from_cache and not b.stale
    clock.advance(seconds=601)
    await c.get("volcano/list", ttl=600)
    assert vlist.call_count == 2


@respx.mock
async def test_fresh_skips_cache_read(cfg, engine, clock):
    respx.post(LOGIN).mock(return_value=login_ok())
    vlist = respx.get(VLIST).mock(return_value=httpx.Response(200, json=VOLCANOES))
    c = make_client(cfg, engine, clock)
    await c.get("volcano/list", ttl=600)
    await c.get("volcano/list", ttl=600, fresh=True)
    assert vlist.call_count == 2


@respx.mock
async def test_stale_served_on_5xx_after_one_retry(cfg, engine, clock):
    respx.post(LOGIN).mock(return_value=login_ok())
    vlist = respx.get(VLIST).mock(side_effect=[httpx.Response(200, json=VOLCANOES),
                                               httpx.Response(503), httpx.Response(502)])
    c = make_client(cfg, engine, clock)
    first = await c.get("volcano/list", ttl=60)
    clock.advance(minutes=5)
    r = await c.get("volcano/list", ttl=60)
    assert vlist.call_count == 3  # original + one retry
    assert r.stale and r.from_cache and r.fetched_at == first.fetched_at
    assert len(r.data) == len(VOLCANOES)


@respx.mock
async def test_network_error_without_cache_raises_unavailable(cfg, engine, clock):
    respx.post(LOGIN).mock(return_value=login_ok())
    vlist = respx.get(VLIST).mock(side_effect=httpx.ConnectTimeout("boom"))
    c = make_client(cfg, engine, clock)
    with pytest.raises(MagmaUnavailable):
        await c.get("volcano/list", ttl=60)
    assert vlist.call_count == 2


@respx.mock
async def test_404_raises_not_found(cfg, engine, clock):
    respx.post(LOGIN).mock(return_value=login_ok())
    respx.get(f"{BASE}/api/v2/volcano/ven/nope").mock(return_value=httpx.Response(404))
    c = make_client(cfg, engine, clock)
    with pytest.raises(MagmaNotFound):
        await c.get("volcano/ven/nope", ttl=3600)


@respx.mock
async def test_single_flight_shares_one_call(cfg, engine, clock):
    respx.post(LOGIN).mock(return_value=login_ok())
    gate = asyncio.Event()

    async def slow(request):
        await gate.wait()
        return httpx.Response(200, json=VOLCANOES)

    vlist = respx.get(VLIST).mock(side_effect=slow)
    c = make_client(cfg, engine, clock)
    tasks = [asyncio.create_task(c.get("volcano/list", ttl=600)) for _ in range(5)]
    await asyncio.sleep(0.05)
    gate.set()
    results = await asyncio.gather(*tasks)
    assert vlist.call_count == 1
    assert all(len(r.data) == len(VOLCANOES) for r in results)


@respx.mock
async def test_secrets_never_logged(cfg, engine, clock, caplog):
    caplog.set_level(logging.DEBUG)
    respx.post(LOGIN).mock(return_value=login_ok())
    respx.get(VLIST).mock(return_value=httpx.Response(200, json=VOLCANOES))
    c = make_client(cfg, engine, clock)
    await c.get("volcano/list")
    text = caplog.text + repr(c.recent_calls())
    assert TOKEN not in text and SECRET not in text
