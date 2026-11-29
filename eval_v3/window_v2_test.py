#!/usr/bin/env python3
"""Locked test of furniture window v2 (eval_v3/WINDOW_V2.md, committed 3e7b35a) against the frozen window, on purchases NOT used to fit v2.

Pre-registered here, committed before the run:
  Units: the 98 route-test furniture purchases (route_test/results_dev.json + results_test.json, awards 2023-08..2026-11), minus any
         whose procedure or notice appears in the 50 purchases that v2 was fitted on (eval_v3/st02_window_check.json via the truth files).
  Building + completion: the evidence finder (Parallel Task API) is asked whether the purchase is the FIRST furnishing of a specific
         new/extended/renovated building and when that building was completed or taken into use; counted only if the answer is yes,
         names the building, and its quote is found word for word in the fetched source (verify.py's rule, both sides normalised).
  Purchase date: the earliest Hilma notice of the purchase's procedure (the call for an own competition; the award for a DPS or
         framework call-off, whose invitation isn't published).
  Metrics: share of units inside v2 (0 .. 12 months before completion) and inside the frozen window (8 .. 17 months before), with
         Wilson 95% intervals. Pass for v2 (fixed now): share inside v2 >= 0.5 AND greater than the frozen window's share.
  One run: refuses if eval_v3/window_v2_test.json exists.

    python -m eval_v3.window_v2_test
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "route_test"))

from collect.parallel_task import run_batch  # noqa: E402
from eval_v3.st02_window_check import wilson  # noqa: E402

V1, V2 = (8, 17), (0, 12)
OUT = os.path.join(HERE, "window_v2_test.json")
SCHEMA = {"type": "json", "json_schema": {"type": "object", "additionalProperties": False,
          "required": ["first_furnishing", "building", "completed_on", "names_building", "quote", "source_url"],
          "properties": {
    "first_furnishing": {"type": "string", "enum": ["yes", "no", "unknown"],
                         "description": "Is this purchase the first furnishing of one specific new, extended or renovated building (not replacements, not a framework for many sites)?"},
    "building": {"type": "string", "description": "Name of that building, or empty"},
    "completed_on": {"type": "string", "description": "When that building was completed, handed over or taken into use: YYYY-MM-DD or YYYY-MM; empty if unknown"},
    "names_building": {"type": "string", "enum": ["yes", "no"]},
    "quote": {"type": "string", "description": "One verbatim sentence from the source that states the completion or opening date"},
    "source_url": {"type": "string"}}}}


def fitted_keys() -> set[str]:
    """Procedure IDs and notice ids cited by the truths of the 50 fitting purchases."""
    rows = json.load(open(os.path.join(HERE, "st02_window_check.json")))
    ids = {r["unit_id"] for r in rows}
    keys = set()
    for p in [os.path.join(HERE, "truth", d) for d in ("train", "test", os.path.join("collector", "test"))]:
        for f in os.listdir(p) if os.path.isdir(p) else []:
            if not f.endswith(".json"):
                continue
            d = json.load(open(os.path.join(p, f)))
            uid = d.get("unit_id") or ""
            if uid in ids or re.sub(r"^(rt_|r0_|known_)", "", f[:-5]) in {re.sub(r"^heldout_t\d_", "", i) for i in ids}:
                txt = json.dumps(d)
                keys |= set(re.findall(r"procedure/(\d+)/", txt)) | set(re.findall(r"\b(?:EF|OLD)-\d+\b", txt))
    return {k for k in keys if k != "0"}


def earliest_notice(url: str, notice: str, award_date: str) -> str:
    import hilma_cache  # noqa: F401
    import buying_route as br
    m = re.search(r"procedure/(\d+)/", url or "")
    if not m or m.group(1) == "0":
        return award_date
    v = br.search({"search": "*", "filter": f"procedureId eq {int(m.group(1))}", "select": "id,datePublished,mainType", "top": 50})
    ds = sorted((n.get("datePublished") or "")[:10] for n in v if n.get("datePublished"))
    return ds[0] if ds else award_date


def ym(s):
    m = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", s or "")
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3) or 15)) if m else None


def main() -> int:
    if os.path.exists(OUT):
        raise SystemExit("window_v2_test.json exists: the test has run.")
    purchases = []
    for f in ("results_dev.json", "results_test.json"):
        d = json.load(open(os.path.join(ROOT, "route_test", f)))
        purchases += next(v for v in d.values() if isinstance(v, list)) if isinstance(d, dict) else d
    fitted = fitted_keys()
    units, excluded = [], []
    for p in purchases:
        m = re.search(r"procedure/(\d+)/", p.get("url") or "")
        if (m and m.group(1) in fitted) or p["notice"] in fitted:
            excluded.append(p["notice"]); continue
        units.append(p)
    items = [{"key": p["notice"], "input": (f"Purchase: '{p['title']}' by {p['buyer']} (Finland), award published {p['award_published']}. "
              "Question: is this the first furnishing of one specific new, extended or renovated building? If yes, which building, and when "
              "was it completed, handed over or taken into use? Use the buyer's news and decisions, the contractor's news and local news.")}
             for p in units]
    res = run_batch(items, SCHEMA, processor="base", workers=16, log=None)
    rows = []
    for p, r in zip(units, res):
        c = r.get("content") or {}
        ok = (c.get("first_furnishing") == "yes" and c.get("names_building") == "yes" and bool(r.get("verified")) and ym(c.get("completed_on")))
        row = {"notice": p["notice"], "title": p["title"], "buyer": p["buyer"], "award_published": p["award_published"], "counted": bool(ok),
               "building": c.get("building"), "completed_on": c.get("completed_on"), "quote": c.get("quote"), "source_url": c.get("source_url"),
               "verified": r.get("verified"), "first_furnishing": c.get("first_furnishing"), "run_id": r.get("run_id")}
        if ok:
            pdate = earliest_notice(p.get("url"), p["notice"], p["award_published"])
            mb = (ym(c["completed_on"]) - dt.date.fromisoformat(pdate)).days / 30.44
            row.update({"purchase_date": pdate, "months_before_completion": round(mb, 1),
                        "inside_v1": V1[0] <= mb <= V1[1], "inside_v2": V2[0] <= mb <= V2[1]})
        rows.append(row)
    sc = [r for r in rows if r["counted"]]
    n, k1, k2 = len(sc), sum(r["inside_v1"] for r in sc), sum(r["inside_v2"] for r in sc)
    res = {"pre_registered_in": "eval_v3/window_v2_test.py (docstring)", "run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "purchases": len(purchases), "excluded_overlap_with_fit": excluded, "asked": len(units), "counted": n,
           "inside_v1": {"k": k1, "n": n, "ci95": wilson(k1, n)}, "inside_v2": {"k": k2, "n": n, "ci95": wilson(k2, n)},
           "pass_v2": bool(n) and k2 / n >= 0.5 and k2 > k1, "rows": rows}
    json.dump(res, open(OUT, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
