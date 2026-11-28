#!/usr/bin/env python3
"""Smoke test for a running live page (stdlib only, so it runs on any laptop or CI box).

    python live/smoke.py --url https://host --user judge --password secret            # auth + replay end to end
    python live/smoke.py --url https://host --user judge --password secret --live     # plus one real live run

Checks: /healthz needs no auth and says only "ok"; the page, /api/status and /api/run refuse missing or wrong
credentials; a replay streams the five steps find, read, check, predict, decide in order and ends with a `result`
that has a window, a light and verified quotes. With --live it also runs one real run (needs ANTHROPIC_API_KEY and
HILMA_API_KEY on the server) within --budget seconds. Exit 0 = all passed; exit 1 = a named check failed.
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

STEPS = ["find", "read", "check", "predict", "decide"]
LIGHTS = {"green", "yellow", "red"}


class Fail(Exception):
    pass


def request(base: str, path: str, auth: tuple[str, str] | None, timeout: float = 30):
    req = urllib.request.Request(base + path)
    if auth:
        req.add_header("Authorization", "Basic " + base64.b64encode(f"{auth[0]}:{auth[1]}".encode()).decode())
    return urllib.request.urlopen(req, timeout=timeout)


def status_of(base: str, path: str, auth) -> tuple[int, str]:
    try:
        with request(base, path, auth) as r:
            return r.status, r.read(500000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read(500000).decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:
        raise Fail(f"cannot reach {base}{path}: {e}")


def sse_events(resp, deadline: float):
    """Yield (event, data) from an SSE response; comments (keep-alives) are skipped. Fails past the deadline."""
    buf = ""
    while True:
        if time.time() > deadline:
            raise Fail("time budget exceeded before the stream ended")
        chunk = resp.read1(4096) if hasattr(resp, "read1") else resp.read(4096)
        if not chunk:
            break
        buf += chunk.decode("utf-8", "replace")
        while "\n\n" in buf:
            block, buf = buf.split("\n\n", 1)
            ev, data = "message", ""
            for line in block.split("\n"):
                if line.startswith("event: "):
                    ev = line[7:]
                elif line.startswith("data: "):
                    data += line[6:]
            if data:
                yield ev, json.loads(data)


def run_stream(base, auth, params: dict, budget: float):
    """Run /api/run, check the contract, return (result, seconds)."""
    t0 = time.time()
    try:
        resp = request(base, "/api/run?" + urllib.parse.urlencode(params), auth, timeout=max(budget, 10))
    except urllib.error.HTTPError as e:
        raise Fail(f"/api/run answered HTTP {e.code}")
    except (urllib.error.URLError, OSError) as e:
        raise Fail(f"/api/run failed: {e}")
    done, running, result = [], [], None
    with resp:
        if "text/event-stream" not in resp.headers.get("Content-Type", ""):
            raise Fail(f"/api/run content-type is {resp.headers.get('Content-Type')!r}, not text/event-stream")
        for ev, data in sse_events(resp, t0 + budget):
            if ev == "error":
                raise Fail(f"server sent an error event: {data.get('message')}")
            if ev == "step":
                if data.get("step") not in STEPS:
                    raise Fail(f"unknown step {data.get('step')!r}")
                if data["status"] == "running":
                    running.append(data["step"])
                elif data["status"] == "done":
                    done.append(data["step"])
                elif data["status"] == "error":
                    raise Fail(f"step {data['step']} failed: {data.get('title')} {data.get('detail', '')}")
            elif ev == "result":
                result = data
    if done != STEPS:
        raise Fail(f"step events arrived as {done}, expected {STEPS}")
    first_running = list(dict.fromkeys(running))          # a step may report "running" several times (one per source)
    if first_running != STEPS[:len(first_running)]:
        raise Fail(f"running events out of order: {first_running}")
    if result is None:
        raise Fail("the stream ended without a `result` event")
    w = result.get("window") or {}
    if not (w.get("earliest") and w.get("latest") and w["earliest"] <= w["latest"]):
        raise Fail(f"result has no usable window: {w}")
    if result.get("light") not in LIGHTS:
        raise Fail(f"result light is {result.get('light')!r}")
    quotes = result.get("quotes") or []
    if not quotes:
        raise Fail("result has no quotes")
    qc = result.get("quote_check") or {}
    if not qc.get("total") or not qc.get("verified"):
        raise Fail(f"no quote was verified word for word: {qc}")
    if any(q.get("verified") is None for q in quotes):
        raise Fail("a quote has no verified flag")
    return result, time.time() - t0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", required=True, help="base URL, e.g. https://pretender.example.com or http://localhost:8080")
    ap.add_argument("--user", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--live", action="store_true", help="also run one real live run (needs both API keys on the server)")
    ap.add_argument("--project", default="Valkean ruusun koulun laajennus")
    ap.add_argument("--buyer", default="Ikaalisten kaupunki")
    ap.add_argument("--replay-project", default="noodi")
    ap.add_argument("--budget", type=float, default=90, help="seconds allowed for the live run (default 90, the page's own limit)")
    a = ap.parse_args(argv)
    base, auth = a.url.rstrip("/"), (a.user, a.password)
    ok = True

    def check(name, fn):
        nonlocal ok
        try:
            msg = fn()
            print(f"PASS  {name}" + (f"  ({msg})" if msg else ""))
        except Fail as e:
            ok = False
            print(f"FAIL  {name}: {e}")
        except Exception as e:  # a bug in the smoke test or the server must not look like a pass
            ok = False
            print(f"FAIL  {name}: {type(e).__name__}: {e}")

    def healthz():
        code, body = status_of(base, "/healthz", None)
        if code != 200 or body.strip() != "ok":
            raise Fail(f"expected 200 'ok' without auth, got {code} {body[:60]!r}")

    def needs_auth():
        for path in ("/", "/api/status", "/api/run?mode=replay&project=" + a.replay_project):
            for creds, label in ((None, "no credentials"), ((a.user, a.password + "x"), "wrong password")):
                code, _ = status_of(base, path, creds)
                if code != 401:
                    raise Fail(f"{path} with {label} answered {code}, expected 401")

    def status():
        code, body = status_of(base, "/api/status", auth)
        if code != 200:
            raise Fail(f"/api/status with credentials answered {code}")
        s = json.loads(body)
        return f"live_available={s.get('live_available')}"

    def replay():
        res, secs = run_stream(base, auth, {"mode": "replay", "project": a.replay_project}, 120)
        qc = res["quote_check"]
        if qc["verified"] != qc["total"]:
            raise Fail(f"replay should verify every quote, got {qc}")
        return f"{res['project']}: light {res['light']}, window {res['window']['earliest']}..{res['window']['latest']}, quotes {qc['verified']}/{qc['total']}, {secs:.0f}s"

    def live():
        res, secs = run_stream(base, auth, {"mode": "live", "project": a.project, "buyer": a.buyer}, a.budget)
        qc = res["quote_check"]
        if res.get("mode") != "live":
            raise Fail(f"result mode is {res.get('mode')!r}, not 'live'")
        return f"light {res['light']}, window {res['window']['earliest']}..{res['window']['latest']}, quotes {qc['verified']}/{qc['total']}, {secs:.0f}s of {a.budget:.0f}s"

    check("healthz is open and says only ok", healthz)
    check("page, status and run refuse missing/wrong credentials", needs_auth)
    check("status with credentials", status)
    check("replay: five steps in order, then result", replay)
    if a.live:
        check("live run within budget", live)
    else:
        print("SKIP  live run (pass --live; needs ANTHROPIC_API_KEY and HILMA_API_KEY on the server)")
    print("ALL PASSED" if ok else "SMOKE TEST FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
