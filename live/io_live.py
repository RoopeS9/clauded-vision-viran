"""Live I/O for the pipeline: Claude web search (find), fetch + extract (read), Hilma (route)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re

from pipeline import FIND_MODEL, MAX_SOURCES, ROOT  # noqa: F401  (pipeline puts the repo root on sys.path)

import buying_route as br
import extract_evidence as ee

DATA_DIR = os.environ.get("LIVE_DATA_DIR", os.path.join(ROOT, "live", "data"))

FIND_PROMPT = """Find public web pages that can tell when a public building project will be finished, so we can predict \
when its {product} will be tendered.

Project: {project}
Buyer (may be empty): {buyer}
Today: {today}

Prefer pages from the buyer (council decisions, project pages, news), the main contractor's press release, and local news. \
Pages must be about this exact project and published on or before today. Search in Finnish first if the project is Finnish.

Finish with one JSON object in a ```json block, nothing after it:
{{"buyer": "<the contracting authority's name as a Finnish procurement notice would show it, e.g. 'Ikaalisten kaupunki'>",
  "sources": [{{"url": "<a URL that appeared in your search results>", "why": "<few words>"}}]}}
At most {n} sources, best first."""


def keys_status() -> tuple[bool, str]:
    missing = [k for k in ("ANTHROPIC_API_KEY", "HILMA_API_KEY") if not os.environ.get(k)]
    if missing:
        return False, "Live mode needs " + " and ".join(missing) + " on the server. Replay works without keys."
    return True, ""


def _blocks(resp):
    return list(getattr(resp, "content", []) or [])


def claude_find(client, project: str, buyer: str, today: dt.date, model: str = FIND_MODEL, product: str = "furniture") -> tuple[str, list[dict]]:
    """Ask Claude (server-side web search) for sources. Only URLs that really appeared in search results are kept."""
    tools = [{"type": "web_search_20260209", "name": "web_search", "max_uses": 6}]
    messages = [{"role": "user", "content": FIND_PROMPT.format(project=project, buyer=buyer or "(unknown)", today=today, n=MAX_SOURCES, product=product)}]
    seen: dict[str, dict] = {}
    text = ""
    for _ in range(4):  # pause_turn: the server paused a long search turn, send it back to continue
        resp = client.beta.messages.create(model=model, max_tokens=8000, tools=tools, messages=messages,
                                           betas=["server-side-fallback-2026-07-01"], fallbacks="default")
        blocks = _blocks(resp)
        for b in blocks:
            if getattr(b, "type", "") == "web_search_tool_result" and isinstance(getattr(b, "content", None), list):
                for r in b.content:
                    if getattr(r, "url", None):
                        seen.setdefault(r.url, {"url": r.url, "title": getattr(r, "title", "") or "", "published_at": getattr(r, "page_age", None)})
        text = "".join(getattr(b, "text", "") for b in blocks if getattr(b, "type", "") == "text")
        if getattr(resp, "stop_reason", "") != "pause_turn":
            break
        messages = messages + [{"role": "assistant", "content": blocks}]
    picked, found_buyer = [], buyer
    m = re.search(r"```json\s*(\{.*?\})\s*```", text, re.S)
    if m:
        try:
            obj = json.loads(m.group(1))
            found_buyer = buyer or obj.get("buyer") or ""
            picked = [seen[s["url"]] for s in obj.get("sources", []) if s.get("url") in seen]
        except (ValueError, AttributeError, TypeError):
            pass
    if not picked:
        picked = list(seen.values())
    return found_buyer, picked[:MAX_SOURCES]


def make_finder(client, today: dt.date, product: str = "furniture"):
    def finder(project, buyer, url):
        if url:
            return buyer, [{"url": url, "title": url, "published_at": None}]
        return claude_find(client, project, buyer, today, product=product)
    return finder


def make_reader(today: dt.date, extract=None):
    """Fetch, snapshot (to LIVE_DATA_DIR) and extract with extract_evidence.py. `extract` can be swapped in tests."""
    extract = extract or ee.extract
    ee.SNAPSHOT_DIR = os.path.join(DATA_DIR, "sources")

    def reader(source, project, buyer):
        retrieved = today.isoformat()
        final_url, text = ee.fetch(source["url"])
        snapshot = ee.save_snapshot(final_url, text, retrieved)
        out = extract(text[:ee.MAX_CHARS], final_url, project, buyer)
        ev_id = "ev_live_" + hashlib.sha1(final_url.encode()).hexdigest()[:8]
        rec = ee.to_evidence(ev_id, final_url, out, snapshot, retrieved)
        rec["evidence"]["retrieved_via"] = "manual"
        return rec
    return reader


def hilma_router(buyer: str, as_of: dt.date) -> dict:
    return br.check(buyer, "39", as_of)


def make_router(route_cpv: str = "39"):
    """Hilma route check for an industry's CPV prefix (industries/<id>.yaml live.route_cpv). Furniture is the original hilma_router."""
    return lambda buyer, as_of: br.check(buyer, route_cpv, as_of)
