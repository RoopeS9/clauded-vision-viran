#!/usr/bin/env python3
"""Second fetcher for the quote check: a rendering fetch (Parallel Extract API) for pages the plain fetcher cannot read.

The rule stays word for word. Two tiers, reported separately:
  tier 1  plain fetch (extract_evidence.fetch), both sides through verify._canon          -> "found in the fetched page"
  tier 2  rendered fetch (scripts run, PDF tables read), markup removed from both sides    -> "found in the rendered page"
Tier 2 removes only markup: markdown link targets, emphasis marks, heading marks and table bars. Every word of the quote must
still appear, in order.

    from sources.fetch2 import check_quote
    ok, tier, note = check_quote(url, quote)
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
CACHE = os.path.join(HERE, ".cache_rendered")
API = "https://api.parallel.ai/v1/extract"


def strip_markup(s: str) -> str:
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", s or "")          # images
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)              # [text](url) -> text
    s = re.sub(r"[*_`#>|\\]", " ", s)                           # emphasis, headings, table bars, escapes
    s = re.sub(r"(?m)^\s*[-:\s]{3,}$", " ", s)                  # table rules
    return s


def rendered_text(url: str) -> tuple[str | None, str]:
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + ".json")
    if os.path.exists(path):
        d = json.load(open(path))
        return d.get("text"), d.get("note", "cache")
    body = json.dumps({"urls": [url], "advanced_settings": {"full_content": {"max_chars_per_result": 400000}}}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={"Content-Type": "application/json",
                                 "x-api-key": os.environ.get("PARALLEL_API_KEY", "proxy-injected")})
    text, note = None, ""
    try:
        with urllib.request.urlopen(req, timeout=150) as r:
            d = json.loads(r.read().decode())
        res = d.get("results") or []
        if res and res[0].get("full_content"):
            text, note = res[0]["full_content"], f"rendered {len(res[0]['full_content'])} chars"
        else:
            note = "no content: " + json.dumps(d.get("errors") or [])[:160]
    except urllib.error.HTTPError as e:
        note = f"HTTP {e.code}: {e.read().decode()[:160]}"
    except Exception as e:  # noqa: BLE001
        note = f"{type(e).__name__}: {str(e)[:120]}"
        return None, note                                        # transient: do not cache
    json.dump({"url": url, "text": text, "note": note}, open(path, "w"), ensure_ascii=False)
    return text, note


def check_quote(url: str, quote: str, plain_first: bool = True) -> tuple[bool, int, str]:
    """(found, tier, note). tier 1 = plain fetch, tier 2 = rendered fetch with markup removed, 0 = not found."""
    import verify as V
    if not url or not quote or not url.startswith("http"):
        return False, 0, "no url or quote"
    if plain_first:
        try:
            import extract_evidence as ee
            _, text = ee.fetch(url)
            if V.quote_in(quote, V._canon(text)):
                return True, 1, "plain fetch"
        except Exception as e:  # noqa: BLE001
            pass
    text, note = rendered_text(url)
    if text and V.quote_in(strip_markup(quote), V._canon(strip_markup(text))):
        return True, 2, note
    return False, 0, note
