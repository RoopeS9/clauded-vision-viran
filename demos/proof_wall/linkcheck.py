#!/usr/bin/env python3
"""Re-open every signal page of the proof wall and look for the stored quote, word for word.
Run from anywhere: python3 demos/proof_wall/linkcheck.py   (then rebuild with build.py)
Writes demos/proof_wall/linkcheck.json: {row_id: {found, tier, note, opened, checked}}.
  found true        the quote is on the page today
  found false       the page opened, the quote was not in the text we got
  found null        not checkable: page could not be opened, no quote stored, or a TED page (not tried)
A rerun keeps rows that already have a true/false answer and only retries the ones that could not be opened.
Tender links are not part of this check.
Tier 3 (set by hand on 29 Nov 2026 for m022 and m065, two kohesio.ec.europa.eu pages): the page prints its start date in the
reader's time zone, the rendering service reads it on American time and gets the day before. linkcheck_browser.js opens both
pages in a real browser under Helsinki, UTC and New York time and prints the date line; under Helsinki and UTC it is the quote."""
import json, os, sys, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
TODAY = "2026-11-29"
from sources import fetch2  # noqa: E402
import extract_evidence as ee  # noqa: E402

# fresh pages only: do not reuse the older rendered-page cache in sources/
fetch2.CACHE = os.environ.get("LINKCHECK_CACHE") or str(OUT / (".linkcheck_pages_" + TODAY))

# keep one row under about 60 seconds: 15 s plain fetch, 45 s rendering fetch
_urlopen = urllib.request.urlopen
def _capped(req, *a, timeout=30, **k):
    url = req.full_url if hasattr(req, "full_url") else str(req)
    return _urlopen(req, *a, timeout=min(timeout, 45 if url.startswith(fetch2.API) else 15), **k)
urllib.request.urlopen = _capped

tl = threading.local()
_fetch = ee.fetch
def _fetch_noted(url):
    final, text = _fetch(url)
    tl.plain = len(text or "")
    return final, text
ee.fetch = _fetch_noted


def one(url, quote):
    tl.plain = 0
    try:
        found, tier, note = fetch2.check_quote(url, quote)
    except Exception as e:  # noqa: BLE001
        found, tier, note = False, 0, f"{type(e).__name__}: {str(e)[:120]}"
    opened = bool(found) or tl.plain > 200 or note.startswith("rendered") or note == "cache"
    if not found and tl.plain:
        note = f"plain fetch {tl.plain} chars; " + note
    return dict(found=bool(found) if opened else None, tier=tier, note=note, opened=opened, checked=TODAY)


def main():
    rows = json.load(open(OUT / "data.json", encoding="utf-8"))["rows"]
    path = OUT / "linkcheck.json"
    res = json.load(open(path, encoding="utf-8")) if path.exists() else {}
    todo = {}
    for r in rows:
        rid, url, quote = r["id"], r.get("source_url") or "", r.get("quote") or ""
        old = res.get(rid)
        if old and old.get("checked") == TODAY and old.get("found") is not None:
            continue
        if not quote:
            res[rid] = dict(found=None, tier=0, note="no quote stored", opened=False, checked=TODAY)
        elif not url.startswith("http"):
            res[rid] = dict(found=None, tier=0, note="no source link", opened=False, checked=TODAY)
        elif "ted.europa.eu" in url:
            res[rid] = dict(found=None, tier=0, note="TED page, not tried (answers machines with a bot challenge)", opened=False, checked=TODAY)
        else:
            todo.setdefault((url, quote), []).append(rid)
    lock = threading.Lock()
    def work(item):
        (url, quote), ids = item
        out = one(url, quote)
        with lock:
            for i in ids:
                res[i] = out
            path.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
            print(("yes " if out["found"] else "NO  " if out["found"] is False else "??  ") + ",".join(ids), "|", out["note"][:90], flush=True)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(work, todo.items()))
    path.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    v = [res[r["id"]]["found"] for r in rows]
    print("rows", len(v), "found", v.count(True), "not found", v.count(False), "not checkable", v.count(None))


if __name__ == "__main__":
    main()
