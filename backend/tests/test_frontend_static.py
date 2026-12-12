"""FE1: the built console is served at / (SPA fallback); API, receipt pages and docs are untouched."""

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import TEST_BASE_URL, login

INDEX = "<!doctype html><title>console</title><div id=root></div>"


@pytest.fixture
def dist(tmp_path):
    d = tmp_path / "dist"
    (d / "assets").mkdir(parents=True)
    (d / "index.html").write_text(INDEX, encoding="utf-8")
    (d / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")
    (d / "favicon.svg").write_text("<svg/>", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("outside dist", encoding="utf-8")
    return d


@pytest.fixture
def served(settings, dist):
    with TestClient(create_app(settings.model_copy(update={"frontend_dist": dist})), base_url=TEST_BASE_URL) as c:
        yield c


@pytest.mark.parametrize("path", ["/", "/drafts/5", "/villages", "/login"])
def test_console_routes_get_index(served, path):
    r = served.get(path)
    assert r.status_code == 200 and r.text == INDEX
    assert r.headers["cache-control"] == "no-cache"


def test_files_from_dist_are_served(served):
    assert served.get("/assets/app.js").text == "console.log(1)"
    assert served.get("/favicon.svg").text == "<svg/>"


def test_nothing_outside_dist(served):
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt"):
        r = served.get(path)
        assert "outside dist" not in r.text, path


def test_api_receipts_and_docs_keep_their_own_responses(served):
    r = served.get("/api/nope")
    assert r.status_code == 404 and r.json() == {"detail": "Not Found"}
    assert served.get("/api").status_code == 404
    assert served.get("/r/AAAAAAAAAAA").status_code == 404
    assert "Tautan tidak ditemukan" in served.get("/r/AAAAAAAAAAA").text
    assert served.get("/openapi.json").json()["info"]["title"]
    assert served.get("/docs").status_code == 200 and INDEX not in served.get("/docs").text
    login(served)
    assert served.get("/api/auth/me").json()["username"] == "operator"


def test_no_build_no_console(client):
    assert client.get("/").status_code == 404
