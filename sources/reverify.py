#!/usr/bin/env python3
"""Re-check unverified quotes with the rendering fetcher (sources/fetch2.py, tier 2). Added after the first runs (29 Nov, 04:20);
first-run (tier 1) results stay in each trace as verified_tier = 1.

    python -m sources.reverify sources/results/money_traces.json sources/results/visibility/traces.json
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

from sources.fetch2 import check_quote


def one(r):
    c = r.get("content") or {}
    if r.get("verified"):
        return True, r.get("verified_tier", 1), r.get("verify_note", "")
    if not isinstance(c, dict) or c.get("found") != "yes":
        return False, 0, r.get("verify_note", "")
    return check_quote(c.get("source_url"), c.get("quote"), plain_first=False)


for path in sys.argv[1:]:
    rows = json.load(open(path))
    before = sum(bool(r.get("verified")) for r in rows)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for r, (ok, tier, note) in zip(rows, pool.map(one, rows)):
            r["verified"], r["verified_tier"], r["verify_note"] = ok, tier, note
    json.dump(rows, open(path, "w"), ensure_ascii=False, indent=1)
    found = sum((r.get("content") or {}).get("found") == "yes" for r in rows)
    print(path, "found", found, "verified before", before, "after", sum(bool(r["verified"]) for r in rows),
          "tier2", sum(r.get("verified_tier") == 2 for r in rows))
