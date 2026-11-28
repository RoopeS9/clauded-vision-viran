#!/usr/bin/env python3
"""Score round 2 of the held-out ST02 test exactly as r2/PROTOCOL.md and r2/frozen_rule.json say.

Reads only frozen_rule.json, anchors.json (written before outcomes were read) and raw/*.json.
Writes score.json and score.md next to this file.
    python cases/heldout/r2/score.py
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from score import add_months, wilson, d  # noqa: E402  (round-1 helpers, unchanged)

RULE = json.load(open(os.path.join(HERE, "frozen_rule.json")))
ANCHORS = {k: v for k, v in json.load(open(os.path.join(HERE, "anchors.json"))).items() if not k.startswith("_")}
AS_OF = dt.date.fromisoformat(RULE["evaluated_as_of"])
CALL = {"ContractNotices", "ContractNotice", "competition", "call"}
EARLY = {"PriorInformationNotices", "PriorInformationNotice", "MarketConsultation", "prior_info"}


def match_dates(fm: dict | None):
    """(call_date, award_only_date, early_signal_date) from a raw first_match, whatever shape the agent wrote."""
    if not fm:
        return None, None, None
    t = fm.get("main_type") or fm.get("type") or ""
    when = fm.get("date_published") or fm.get("date")
    if fm.get("call_date"):
        return d(fm["call_date"]), None, None
    if t in CALL:
        return d(when), None, None
    if t in EARLY:
        return None, None, d(when)
    return None, d(when) if when else None, None


def main() -> int:
    W = RULE["window_months"]
    rows, missing = [], []
    for path in sorted(glob.glob(os.path.join(HERE, "raw", "*.json"))):
        cid = os.path.basename(path)[:-5]
        if cid not in ANCHORS:
            missing.append(cid)
            continue
        r = json.load(open(path))
        phrase, aday = ANCHORS[cid]
        anc = d(aday)
        made = d(r["signal_knowable_at"])
        w = (add_months(anc, W["from"]), add_months(anc, W["to"]))
        call, award_only, early = match_dates(r.get("first_match"))
        if call:
            cat = "hit" if w[0] <= call <= w[1] else ("early" if call < w[0] else "late")
        elif award_only:
            cat = "early" if award_only < w[0] else "unknown_call_date"
        else:
            cat = "none" if w[1] <= AS_OF else "none_window_open"
        route = r.get("buying_route") or {}
        rows.append({
            "id": cid, "project": r.get("project"), "buyer": r.get("buyer"), "made_as_of": made.isoformat(),
            "anchor_phrase": phrase, "anchor": anc.isoformat(), "window": [w[0].isoformat(), w[1].isoformat()],
            "call_date": call.isoformat() if call else None, "award_only_date": award_only.isoformat() if award_only else None,
            "early_signal_date": early.isoformat() if early else None,
            "match_title": (r.get("first_match") or {}).get("title"),
            "months_rel_anchor": round((call - anc).days / 30.44, 1) if call else None,
            "lead_days": (call - made).days if call else None,
            "category": cat, "route_verdict": route.get("verdict"),
        })
    n = len(rows)
    timed = [r for r in rows if r["call_date"]]
    th = sum(r["category"] == "hit" for r in timed)
    hits = sum(r["category"] == "hit" for r in rows)
    visible = [r for r in rows if r["call_date"] or r["award_only_date"]]
    by_route: dict[str, list[int]] = {}
    for r in rows:
        v = by_route.setdefault(r["route_verdict"] or "?", [0, 0])
        v[0] += 1
        v[1] += bool(r["call_date"] or r["award_only_date"])
    leads = sorted(r["lead_days"] for r in timed)
    timing_rate = th / len(timed) if timed else 0.0
    out = {
        "rule": RULE, "n": n, "unanchored_raw_files": missing,
        "timing_hits": th, "timing_n": len(timed), "timing_rate": round(timing_rate, 3), "timing_ci95": wilson(th, len(timed)),
        "pass": bool(timed) and timing_rate >= 0.60,
        "hit_overall": hits, "visible": len(visible),
        "visible_by_route": {k: {"cases": a, "visible": b} for k, (a, b) in by_route.items()},
        "lead_days": leads, "months_rel_anchor": sorted(r["months_rel_anchor"] for r in timed),
        "cases": rows,
    }
    json.dump(out, open(os.path.join(HERE, "score.json"), "w"), ensure_ascii=False, indent=1)
    ci = out["timing_ci95"]
    L = ["# Held-out ST02 test, round 2: score", "",
         f"Frozen rule `frozen_rule.json` (window anchor {W['from']}..{W['to']} months), anchors from `anchors.json`. Evaluated as of {AS_OF}.", "",
         "| Metric | Result |", "|---|---|",
         f"| Cases | {n} |",
         f"| **Timing (primary):** visible dated calls inside the window | {th}/{len(timed)}" + (f" = {timing_rate:.0%} (95% CI {ci[0]:.0%}–{ci[1]:.0%})" if timed else "") + " |",
         f"| Pre-registered pass (timing ≥ 60%) | {'PASS' if out['pass'] else 'NOT SHOWN'} |",
         f"| Overall hits / all cases | {hits}/{n} |",
         f"| A named furniture call or award visible | {len(visible)}/{n} |",
         f"| Visible, by buying route known beforehand | {out['visible_by_route']} |",
         f"| Call timing vs completion (months) | {out['months_rel_anchor']} |",
         f"| Lead, statement → call (days) | {leads} vs a 30-day median bid window |",
         "", "| Case | Stated (as of) | Anchor | Window | Call | Result |", "|---|---|---|---|---|---|"]
    for r in rows:
        callv = r["call_date"] or (f"award {r['award_only_date']}" if r["award_only_date"] else ("PIN " + r["early_signal_date"] if r["early_signal_date"] else "none found"))
        L.append(f"| {r['project']} ({r['buyer']}) | {r['made_as_of']} | {r['anchor']} | {r['window'][0]}..{r['window'][1]} | {callv} | {r['category']} |")
    if missing:
        L += ["", f"Not scored (no anchor written before outcomes): {missing}"]
    open(os.path.join(HERE, "score.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
