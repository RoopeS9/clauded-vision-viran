"""Parallel finder (live/io_live.py): pure tests, no network."""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import io_live  # noqa: E402

RESP = {"results": [
    {"url": "https://city.fi/project", "title": "Project page", "publish_date": "2025-02-01"},
    {"url": "https://news.fi/later", "title": "Later news", "publish_date": "2026-05-01"},
    {"url": "https://contractor.fi/press", "title": "Press release", "publish_date": None}]}


def test_parallel_find_drops_pages_after_the_prediction_date_and_sends_queries():
    seen = {}
    def post(url, body):
        seen.update(body, url=url); return RESP
    out = io_live.parallel_find("Koulu X", "X kaupunki", dt.date(2025, 6, 1), post=post)
    assert [s["url"] for s in out] == ["https://city.fi/project", "https://contractor.fi/press"]
    assert all(s["found_by"] == "parallel" for s in out)
    assert seen["url"] == io_live.PARALLEL_URL and "Koulu X valmistuu" in seen["search_queries"] and "X kaupunki Koulu X" in seen["search_queries"]


def test_merge_interleaves_dedupes_and_caps():
    a = [{"url": "a1"}, {"url": "shared"}, {"url": "a3"}]
    b = [{"url": "shared"}, {"url": "b2"}]
    assert [s["url"] for s in io_live.merge_sources(a, b, 4)] == ["a1", "shared", "b2", "a3"]


def test_finder_uses_parallel_only_when_enabled(monkeypatch):
    monkeypatch.setattr(io_live, "claude_find", lambda client, project, buyer, today, product="furniture": ("B", [{"url": "c1", "title": "", "published_at": None}]))
    calls = []
    par = lambda project, buyer, today, product: calls.append(1) or [{"url": "p1", "title": "", "published_at": None, "found_by": "parallel"}]
    off = io_live.make_finder(None, dt.date(2025, 1, 1), use_parallel=False, parallel=par)
    assert [s["url"] for s in off("P", "", None)[1]] == ["c1"] and not calls
    on = io_live.make_finder(None, dt.date(2025, 1, 1), use_parallel=True, parallel=par)
    buyer, src = on("P", "", None)
    assert buyer == "B" and [s["url"] for s in src] == ["c1", "p1"] and [s["found_by"] for s in src] == ["claude", "parallel"]


def test_parallel_failure_keeps_claude_sources(monkeypatch):
    monkeypatch.setattr(io_live, "claude_find", lambda *a, **k: ("B", [{"url": "c1", "title": "", "published_at": None}]))
    def boom(*a): raise RuntimeError("down")
    f = io_live.make_finder(None, dt.date(2025, 1, 1), use_parallel=True, parallel=boom)
    assert [s["url"] for s in f("P", "", None)[1]] == ["c1"]


def test_pasted_url_skips_both_finders():
    f = io_live.make_finder(None, dt.date(2025, 1, 1), use_parallel=True, parallel=lambda *a: 1 / 0)
    assert f("P", "B", "https://x.fi")[1][0]["url"] == "https://x.fi"
