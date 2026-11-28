"""Retry on 429 and cache Hilma searches on disk (route_test/.cache), so re-runs are cheap and reproducible."""
from __future__ import annotations
import hashlib, json, os, time, urllib.error, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import buying_route as br

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")
os.makedirs(CACHE, exist_ok=True)
_raw = br.search


def search(body: dict) -> list[dict]:
    key = hashlib.sha1(json.dumps(body, sort_keys=True).encode()).hexdigest()
    path = os.path.join(CACHE, key + ".json")
    if os.path.exists(path):
        return json.load(open(path))
    for attempt in range(8):
        try:
            v = _raw(body); break
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 7: raise
            time.sleep(min(60, 2 ** attempt * 2))
    json.dump(v, open(path, "w"), ensure_ascii=False)
    time.sleep(0.15)
    return v


br.search = search
