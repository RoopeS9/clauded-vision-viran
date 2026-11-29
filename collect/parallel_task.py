"""Batch research with the Parallel Task API, every answer checked against its source.

One structured task per unit (a building, a project, a grant), run concurrently. Each answer must carry a verbatim quote and the
URL it came from; `verify_quote` fetches that URL with the repo's own fetcher (HTML and PDF) and checks the quote word for word
(verify.quote_in). Only a quote found in the fetched page counts as `opened: true`; anything else is kept as an unverified lead.

    from collect.parallel_task import run_batch
    results = run_batch(items, schema, processor="base", workers=16)   # items: [{"key": ..., "input": "..."}]

The API key comes from PARALLEL_API_KEY (in a cloud session the proxy injects it; set the variable to a placeholder).
Results are cached on disk (collect/.cache/) by a hash of processor + schema + input, so re-runs are free and reproducible.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
CACHE = os.path.join(HERE, ".cache")
API = "https://api.parallel.ai/v1/tasks/runs"


def _call(method: str, url: str, body: dict | None = None, timeout: int = 700) -> tuple[int, object]:
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"Content-Type": "application/json", "x-api-key": os.environ.get("PARALLEL_API_KEY", "proxy-injected")})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:500]
    except (urllib.error.URLError, OSError, TimeoutError) as e:  # connection reset, timeout: retried by run_one
        return 0, f"{type(e).__name__}: {e}"[:300]


def _key(processor: str, schema: dict, inp: str) -> str:
    return hashlib.sha1(json.dumps([processor, schema, inp], sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def run_one(inp: str, schema: dict, processor: str = "base", retries: int = 3) -> dict:
    """{content, basis, run_id, seconds, error}; cached."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, _key(processor, schema, inp) + ".json")
    if os.path.exists(path):
        return json.load(open(path))
    t0, err = time.time(), None
    for i in range(retries):
        st, r = _call("POST", API, {"input": inp, "processor": processor, "task_spec": {"output_schema": schema}}, timeout=60)
        if st in (200, 201, 202) and isinstance(r, dict):
            st, res = _call("GET", f"{API}/{r['run_id']}/result?timeout=600")
            if st == 200 and isinstance(res, dict):
                out = res.get("output") or {}
                rec = {"content": out.get("content"), "basis": out.get("basis") or [], "run_id": r["run_id"],
                       "processor": processor, "seconds": round(time.time() - t0, 1), "error": None}
                json.dump(rec, open(path, "w"), ensure_ascii=False, indent=1)
                return rec
        err = f"HTTP {st}: {str(r)[:200]}"
        time.sleep(5 * (i + 1))
    return {"content": None, "basis": [], "run_id": None, "processor": processor, "seconds": round(time.time() - t0, 1), "error": err}


def verify_quote(url: str, quote: str) -> tuple[bool, str]:
    """Fetch url (HTML or PDF) and check the quote word for word. Returns (found, note)."""
    if not url or not quote:
        return False, "no url or quote"
    try:
        import extract_evidence as ee
        import verify as V
        final, text = ee.fetch(url)
        return (V.quote_in(quote, V._canon(text)), f"fetched {final[:120]}")  # canonicalise both sides, as verify.py does
    except Exception as e:  # noqa: BLE001 - a page we can't fetch is an unverified lead, not an error
        return False, f"fetch failed: {type(e).__name__}: {str(e)[:120]}"


def run_batch(items: list[dict], schema: dict, processor: str = "base", workers: int = 16, verify: bool = True,
              quote_field: str = "quote", url_field: str = "source_url", log=print) -> list[dict]:
    """items: [{key, input}] -> [{key, content, basis, verified, verify_note, seconds, error}] in input order."""
    out: dict[str, dict] = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {pool.submit(run_one, it["input"], schema, processor): it for it in items}
        for f in as_completed(futs):
            it = futs[f]
            r = dict(f.result(), key=it["key"])
            c = r.get("content") or {}
            if verify and isinstance(c, dict) and c.get(quote_field):
                r["verified"], r["verify_note"] = verify_quote(c.get(url_field), c.get(quote_field))
            else:
                r["verified"], r["verify_note"] = False, "no quote"
            out[it["key"]] = r
            if log:
                log(f"{it['key'][:44]:44s} {str((c or {}).get('route') or (c or {}).get('answer') or '')[:22]:22s} "
                    f"verified={r['verified']} {r['seconds']}s {r.get('error') or ''}")
    return [out[it["key"]] for it in items]
