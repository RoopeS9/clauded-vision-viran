#!/usr/bin/env python3
"""Automatic truth for the furniture route question (Parallel Task API + word-for-word quote check).

    python -m eval_v3.collect_truth --split train     # validate against the agents' truths
    python -m eval_v3.collect_truth --split test      # blind: the collector never sees a prediction

Writes eval_v3/truth/collector/<split>/<unit_id>.json (the agents' truth files are not touched) and prints agreement.
Acceptance rule (fixed before any run): a collector label counts only if it is a route label AND its quote was found word for word
in the fetched source; otherwise the unit is UNKNOWN with the unverified answer kept in notes as a lead.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from collect.parallel_task import run_batch  # noqa: E402

LABELS = ["OPEN", "DPS", "FRAMEWORK_CALL_OFF", "INSIDE_CONSTRUCTION_CONTRACT", "LEASE_OR_LIFECYCLE", "USER_BOUGHT", "SMALL_DIRECT", "NOT_YET", "UNKNOWN"]
SCHEMA = {"type": "json", "json_schema": {"type": "object", "additionalProperties": False,
          "required": ["route", "names_building", "decided_on", "value_eur", "quote", "source_url"],
          "properties": {
    "route": {"type": "string", "enum": LABELS, "description":
              "How this building's loose furniture (irtokalusteet, first furnishing) was bought. OPEN: the buyer's own open call for it. "
              "DPS: a call-off under a dynamic purchasing system (e.g. Hansel's school-furniture DPS). FRAMEWORK_CALL_OFF: an order or "
              "mini-competition (minikilpailutus, kevennetty kilpailutus) under a framework (own, or joint such as Tuomi Logistiikka, "
              "Sarastia, KL-Kuntahankinnat). INSIDE_CONSTRUCTION_CONTRACT: furniture included in the construction contract. "
              "LEASE_OR_LIFECYCLE: leased building / life-cycle contract covers it. USER_BOUGHT: the user organisation bought it, route "
              "unknown. NOT_YET: the building isn't finished or furnished yet. UNKNOWN: no source names how this building's furniture was bought."},
    "names_building": {"type": "string", "enum": ["yes", "no"], "description": "Does the quoted source name this specific building?"},
    "decided_on": {"type": "string", "description": "Date of the purchase decision or notice, YYYY-MM-DD, or empty"},
    "value_eur": {"type": "string", "description": "Value in euros if stated, else empty"},
    "quote": {"type": "string", "description": "One verbatim sentence, in the source's language, that states the route (empty if UNKNOWN)"},
    "source_url": {"type": "string", "description": "URL of the document the quote is from (empty if UNKNOWN)"}}}}


def question(u: dict) -> str:
    names = ", ".join(dict.fromkeys([u.get("name") or ""] + list(u.get("aliases") or [])))
    return (f"Building: {names} ({(u.get('building_type') or '').replace('_', ' ')}), {u.get('municipality') or ''}, Finland. "
            f"Owner/buyer: {', '.join(u.get('buyer_names') or [])}. Construction completed around {u.get('completion', {}).get('date', '?')}. "
            "Question: how was this building's loose furniture (irtokalusteet, first furnishing) bought? Look for the buyer's decisions "
            "and minutes (paatokset.hel.fi, *.cloudnc.fi, Dynasty/oncloudos, Tweb), Hilma notices (hankintailmoitukset.fi), Hansel DPS "
            "call-offs, supplier reference pages and local news. Answer UNKNOWN unless a source names this building and how its furniture was bought.")


def agent_truth(unit_id: str, split: str) -> dict | None:
    if split == "test":
        p = os.path.join(HERE, "truth", "test", f"{unit_id}.json")
        return json.load(open(p)) if os.path.exists(p) else None
    for pref in ("rt_", "r0_", "known_"):
        for p in glob.glob(os.path.join(HERE, "truth", "train", f"{pref}*.json")):
            d = json.load(open(p))
            if d.get("unit_id") == unit_id or os.path.basename(p)[len(pref):-5] == unit_id:
                return d
    return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["train", "test"], required=True)
    ap.add_argument("--processor", default="base")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    units = [u for u in json.load(open(os.path.join(HERE, "units.json"))) if u.get("split") == a.split]
    if a.limit:
        units = units[:a.limit]
    res = run_batch([{"key": u["unit_id"], "input": question(u)} for u in units], SCHEMA, processor=a.processor, workers=16)
    out_dir = os.path.join(HERE, "truth", "collector", a.split)
    os.makedirs(out_dir, exist_ok=True)
    rows = []
    for u, r in zip(units, res):
        c = r.get("content") or {}
        raw = c.get("route") or "UNKNOWN"
        accepted = raw if (raw not in ("UNKNOWN",) and r.get("verified") and c.get("names_building") == "yes") else "UNKNOWN"
        rec = {"unit_id": u["unit_id"], "label": accepted, "value_eur": c.get("value_eur") or None, "decided_on": c.get("decided_on") or None,
               "evidence": ([{"url": c.get("source_url"), "date": c.get("decided_on") or None, "quote": c.get("quote"), "opened": bool(r.get("verified")),
                              "source_type": "collector"}] if c.get("quote") else []),
               "notes": f"collector: Parallel Task API ({r.get('processor')}, run {r.get('run_id')}); raw answer {raw}, names_building "
                        f"{c.get('names_building')}; quote check: {r.get('verify_note')}" + (f"; error {r.get('error')}" if r.get("error") else ""),
               "collector": {"raw_label": raw, "verified": r.get("verified"), "seconds": r.get("seconds"),
                             "basis": [{"field": b.get("field"), "confidence": b.get("confidence"),
                                        "urls": [x.get("url") for x in (b.get("citations") or [])][:3]} for b in r.get("basis") or []]}}
        json.dump(rec, open(os.path.join(out_dir, f"{u['unit_id']}.json"), "w"), ensure_ascii=False, indent=1)
        t = agent_truth(u["unit_id"], a.split)
        rows.append({"unit_id": u["unit_id"], "collector": accepted, "raw": raw, "verified": r.get("verified"),
                     "agent": (t or {}).get("label", "-"), "seconds": r.get("seconds")})
    n = len(rows)
    known_agent = [r for r in rows if r["agent"] not in ("UNKNOWN", "NOT_YET", "-")]
    both = [r for r in known_agent if r["collector"] not in ("UNKNOWN",)]
    print(json.dumps({
        "split": a.split, "n": n, "collector_labels": dict(Counter(r["collector"] for r in rows)),
        "raw_labels": dict(Counter(r["raw"] for r in rows)), "verified_quotes": sum(bool(r["verified"]) for r in rows),
        "agent_labels": dict(Counter(r["agent"] for r in rows)),
        "agent_known": len(known_agent), "collector_found_on_agent_known": len(both),
        "agree_on_both_known": sum(r["collector"] == r["agent"] for r in both),
        "new_where_agent_unknown": [(r["unit_id"], r["collector"]) for r in rows if r["agent"] in ("UNKNOWN", "-") and r["collector"] != "UNKNOWN"],
        "disagreements": [(r["unit_id"], r["agent"], r["collector"]) for r in both if r["collector"] != r["agent"]],
        "median_seconds": sorted(r["seconds"] or 0 for r in rows)[n // 2] if n else None}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
