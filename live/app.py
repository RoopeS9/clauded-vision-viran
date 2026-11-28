"""Live prediction page: FastAPI, Server-Sent Events, HTTP Basic auth.

    LIVE_USER=... LIVE_PASSWORD=... uvicorn app:app --app-dir live --port 8080

GET /healthz               "ok", the only route without auth (platform health checks)
GET /                      the page
GET /api/status            {live_available, reason, cases:[...]}
GET /api/run?project=&buyer=&url=&mode=live|replay
                           SSE: `step` events, then one `result` (or one `error`) event.
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import os
import secrets
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from fastapi import FastAPI, Query, Request  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse  # noqa: E402

import industry as industry_mod  # noqa: E402
import io_live  # noqa: E402
import pipeline  # noqa: E402
import route_v3  # noqa: E402

CACHE_DIR = os.environ.get("LIVE_CACHE_DIR", os.path.join(HERE, "cache"))
# seconds to wait before an event is sent in replay, so the stream looks like a real run (REPLAY_SPEED=0 turns it off)
REPLAY_DELAY = {("find", "running"): 0.4, ("find", "done"): 2.2, ("read", "running"): 0.5, ("read", "done"): 0.8,
                ("check", "running"): 0.4, ("check", "done"): 1.4, ("predict", "running"): 0.4, ("predict", "done"): 1.6,
                ("decide", "running"): 0.4, ("decide", "done"): 1.8}


def load_cache() -> dict[str, dict]:
    out = {}
    if os.path.isdir(CACHE_DIR):
        for name in sorted(os.listdir(CACHE_DIR)):
            if name.endswith(".json"):
                with open(os.path.join(CACHE_DIR, name), encoding="utf-8") as f:
                    run = json.load(f)
                out[run["meta"]["id"]] = run
    return out


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def match_cached(cache: dict, project: str, industry: str | None = None) -> dict | None:
    """A cached run by id, or by project/title text. With `industry`, only that industry's runs are candidates."""
    q = (project or "").strip().lower()
    if industry:
        cache = {k: r for k, r in cache.items() if run_industry(r) == industry}
    if q in cache:
        return cache[q]
    for run in cache.values():
        m = run["meta"]
        if q and (q in m["project"].lower() or m["project"].lower() in q or q in m["title"].lower()):
            return run
    return None


def run_industry(run: dict) -> str:
    """Caches recorded before the industry parameter are furniture runs."""
    return run["meta"].get("industry") or industry_mod.DEFAULT_INDUSTRY


def replay_stream(run: dict):
    speed = float(os.environ.get("REPLAY_SPEED", "1"))
    for e in run["events"]:
        time.sleep(REPLAY_DELAY.get((e["step"], e["status"]), 0.5) * speed)
        yield sse("step", {**e, "mode": "replay"})
    result = run["result"]
    if "industry" not in result:   # an old furniture cache: say so, the cached bytes stay as recorded
        result = {**result, "industry": industry_mod.public_info(run_industry(run))}
    yield sse("result", {**result, "mode": "replay"})


def safe_url(url: str) -> str | None:
    """None if fine, else why not: only public http(s) pages (the server fetches this URL)."""
    import ipaddress
    import socket
    from urllib.parse import urlparse
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        return "The URL must start with http:// or https://"
    try:
        for info in socket.getaddrinfo(u.hostname, None):
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return "That URL points to a private address."
    except socket.gaierror:
        return "Could not resolve the URL's host."
    return None


def live_stream(project: str, buyer: str, url: str, industry: str = industry_mod.DEFAULT_INDUSTRY):
    if url and (bad := safe_url(url)):
        yield sse("error", {"message": bad})
        return
    ok, reason = io_live.keys_status()
    if not ok:
        yield sse("error", {"message": reason})
        return
    try:
        import anthropic
        today = dt.date.today()
        client = anthropic.Anthropic()
        cfg = industry_mod.live_config(industry)
        gen = pipeline.run_pipeline(project, buyer, url or None, today, finder=io_live.make_finder(client, today, cfg["label"]),
                                    reader=io_live.make_reader(today), router=route_v3.wrap(io_live.make_router(cfg["route_cpv"]), project, industry), industry=industry)
        got_result = False
        last_error = None
        for e in gen:
            if "result" in e:
                got_result = True
                yield sse("result", {**e["result"], "mode": "live"})
            else:
                if e["status"] == "error":
                    last_error = e["title"]
                yield sse("step", {**e, "mode": "live"})
        if not got_result:
            yield sse("error", {"message": last_error or "The run ended without a result."})
    except Exception as exc:  # the stream must end cleanly whatever goes wrong
        yield sse("error", {"message": f"{type(exc).__name__}: {exc}"[:300]})


HEARTBEAT_SECONDS = float(os.environ.get("SSE_HEARTBEAT", "15"))


def with_heartbeat(gen, every: float | None = None):
    """Pass events through; while the pipeline is silent send an SSE comment every `every` s so proxies
    (Cloudflare and most load balancers cut idle responses at 60-100 s) keep the stream open. Clients ignore comments."""
    import queue
    import threading
    every = every or HEARTBEAT_SECONDS
    q: queue.Queue = queue.Queue()
    done = object()

    def pump():
        try:
            for item in gen:
                q.put(item)
        finally:
            q.put(done)

    threading.Thread(target=pump, daemon=True).start()
    while True:
        try:
            item = q.get(timeout=every)
        except queue.Empty:
            yield ": keep-alive\n\n"
            continue
        if item is done:
            return
        yield item


def create_app() -> FastAPI:
    user, password = os.environ.get("LIVE_USER"), os.environ.get("LIVE_PASSWORD")
    if not user or not password:
        raise RuntimeError("LIVE_USER and LIVE_PASSWORD must be set: the page is never served without a password.")
    expected = base64.b64encode(f"{user}:{password}".encode()).decode()
    app = FastAPI(title="Pre-tender live prediction", docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def basic_auth(request: Request, call_next):
        if request.url.path == "/healthz" and request.method in ("GET", "HEAD"):
            return Response("ok", media_type="text/plain")   # deliberately reveals nothing else
        header = request.headers.get("authorization", "")
        scheme, _, token = header.partition(" ")
        if scheme.lower() == "basic" and secrets.compare_digest(token.strip().encode(), expected.encode()):
            return await call_next(request)
        return Response("Authentication required", status_code=401, headers={"WWW-Authenticate": 'Basic realm="Pre-tender live"'})

    @app.get("/")
    def index():
        return FileResponse(os.path.join(HERE, "static", "index.html"), media_type="text/html")

    @app.get("/api/status")
    def status():
        ok, reason = io_live.keys_status()
        cache = load_cache()
        return {"live_available": ok, "reason": reason, "default_industry": industry_mod.DEFAULT_INDUSTRY,
                "industries": industry_mod.list_industries(),
                "cases": [r["meta"] | {"light": r["result"]["light"], "industry": run_industry(r)} for r in cache.values()]}

    @app.get("/api/run")
    def run(project: str = Query(""), buyer: str = Query(""), url: str = Query(""), mode: str = Query("replay"),
            industry: str = Query(industry_mod.DEFAULT_INDUSTRY)):
        industry = (industry or industry_mod.DEFAULT_INDUSTRY).strip()
        if industry not in {i["id"] for i in industry_mod.list_industries()}:
            return JSONResponse({"error": f"unknown industry {industry!r}"}, status_code=400)
        if mode == "replay":
            found = match_cached(load_cache(), project, industry)
            if not found:
                return StreamingResponse(iter([sse("error", {"message": f"No cached {industry.replace('_', ' ')} run matches {project!r}."})]), media_type="text/event-stream")
            stream = replay_stream(found)
        elif mode == "live":
            if not project.strip() and not url.strip():
                return JSONResponse({"error": "project or url required"}, status_code=400)
            stream = with_heartbeat(live_stream(project.strip() or url.strip(), buyer.strip(), url.strip(), industry))
        else:
            return JSONResponse({"error": "mode must be live or replay"}, status_code=400)
        return StreamingResponse(stream, media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    return app


app = create_app()
