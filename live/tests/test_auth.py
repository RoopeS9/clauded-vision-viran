import base64
import time

import pytest
from fastapi.testclient import TestClient

import app as live_app

GOOD = {"Authorization": "Basic " + base64.b64encode(b"judge:secret").decode()}
BAD = {"Authorization": "Basic " + base64.b64encode(b"judge:wrong").decode()}
BEARER = {"Authorization": "Bearer secret"}


@pytest.fixture()
def c():
    return TestClient(live_app.create_app())


def test_healthz_open_and_reveals_only_ok(c):
    for headers in ({}, BAD, GOOD):
        r = c.get("/healthz", headers=headers)
        assert r.status_code == 200 and r.text == "ok" and r.headers["content-type"].startswith("text/plain")
    assert c.head("/healthz").status_code == 200
    assert c.post("/healthz").status_code == 401      # only GET/HEAD are exempt
    assert c.get("/healthz/").status_code == 401      # no path tricks around the exemption
    assert c.get("//healthz").status_code == 401


@pytest.mark.parametrize("path", [
    "/", "/index.html", "/static/index.html", "/static/anything", "/api/status", "/api/run", "/api/run?mode=replay&project=noodi",
    "/api/run?mode=live&project=x", "/docs", "/openapi.json", "/redoc", "/nope", "/healthz/x",
])
def test_every_route_needs_basic_auth(c, path):
    for headers in ({}, BAD, BEARER):
        r = c.get(path, headers=headers)
        assert r.status_code == 401, (path, headers)
        assert r.headers["www-authenticate"].startswith("Basic")
        assert "noodi" not in r.text.lower() and "<html" not in r.text.lower()


def test_other_methods_need_auth_too(c):
    for method in ("post", "put", "delete", "options"):
        assert getattr(c, method)("/api/run").status_code == 401


def test_replay_stream_is_not_served_without_auth_and_is_with_it(c):
    assert c.get("/api/run", params={"mode": "replay", "project": "noodi"}).status_code == 401
    r = c.get("/api/run", params={"mode": "replay", "project": "noodi"}, headers=GOOD)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/event-stream") and "event: result" in r.text


def test_heartbeat_fills_silence_and_passes_events_through():
    def slow():
        yield "a"
        time.sleep(0.35)
        yield "b"
    out = list(live_app.with_heartbeat(slow(), every=0.1))
    assert [x for x in out if not x.startswith(":")] == ["a", "b"]
    assert any(x.startswith(": keep-alive") for x in out)
