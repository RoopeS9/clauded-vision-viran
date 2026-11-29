#!/usr/bin/env python3
"""After-the-fact check of the FROZEN Finnish furniture window (ST02, completion − 17 .. − 8 months, frozen 45c5385 on 28 Nov)
on the purchases found tonight. The window was frozen before these buildings were collected; nothing is re-fitted here.

    python -m eval_v3.st02_window_check      # writes eval_v3/st02_window_check.md and .json

Purchase date = the earliest dated piece of evidence in the unit's truth (usually the call or the decision); completion = the
population's completion date (checked: median 0.5 months from a stated opening, eval_v3/completion_check.md). Units with an
UNKNOWN or NOT_YET truth have no purchase date and are skipped.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from eval_v3 import train_eval as T  # noqa: E402

LAG = (8, 17)


def wilson(k, n):
    if not n:
        return None
    z, p = 1.96, k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(max(0, c - h), 2), round(min(1, c + h), 2)


def pdate(s):
    s = str(s or "")
    if re.match(r"^\d{4}-\d{2}-\d{2}", s):
        return dt.date.fromisoformat(s[:10])
    if re.match(r"^\d{4}-\d{2}", s):
        return dt.date.fromisoformat(s[:7] + "-15")
    return None


def truth(uid, split, tf):
    if split == "test":
        p = os.path.join(HERE, "truth", "test", f"{uid}.json")
        d = json.load(open(p)) if os.path.exists(p) else {}
        if d.get("label") in (None, "UNKNOWN", "NOT_YET"):
            p = os.path.join(HERE, "truth", "collector", "test", f"{uid}.json")
            d2 = json.load(open(p)) if os.path.exists(p) else {}
            if d2.get("label") not in (None, "UNKNOWN"):
                return d2
        return d
    return tf.get(uid) or tf.get(re.sub(r"^heldout_t\d_", "", uid)) or {}


def main() -> int:
    units = json.load(open(os.path.join(HERE, "units.json")))
    tf = T.truth_files()
    rows = []
    for u in units:
        t = truth(u["unit_id"], u["split"], tf)
        lab = str(t.get("label") or "UNKNOWN").split()[0]
        if lab in ("UNKNOWN", "NOT_YET"):
            continue
        ds = [pdate(e.get("date")) for e in t.get("evidence", [])] + [pdate(t.get("decided_on"))]
        ds = [d for d in ds if d and d.year >= 2015]
        if not ds:
            continue
        first, comp = min(ds), dt.date.fromisoformat(u["completion"]["date"])
        m = (comp - first).days / 30.44
        rows.append({"unit_id": u["unit_id"], "split": u["split"], "route": lab, "purchase_date": first.isoformat(),
                     "completion": comp.isoformat(), "months_before_completion": round(m, 1), "inside": LAG[0] <= m <= LAG[1]})
    ms = sorted(r["months_before_completion"] for r in rows)
    n = len(ms)
    q = lambda p: ms[min(n - 1, int(p * n))]
    k = sum(r["inside"] for r in rows)
    by = defaultdict(list)
    for r in rows:
        by[r["route"]].append(r)
    lines = ["# The frozen Finnish furniture window on tonight's purchases (after-the-fact check)", "",
             "Window: completion − 17 .. − 8 months (ST02, frozen 45c5385 on 28 Nov, before these buildings were collected). Not re-fitted.",
             "Purchase date = earliest dated evidence in the truth (call, decision or award); completion = population date.", "",
             f"- **Inside the window: {k} of {n}** ({k / n:.0%}, 95% CI {wilson(k, n)[0]:.0%}–{wilson(k, n)[1]:.0%}).",
             f"- Purchases came a median **{q(0.5):.1f} months before completion** (p25 {q(0.25):.1f}, p75 {q(0.75):.1f}, p10 {q(0.1):.1f}, p90 {q(0.9):.1f}); "
             f"{sum(m < LAG[0] for m in ms)} later than the window (of which {sum(m < 0 for m in ms)} after completion), {sum(m > LAG[1] for m in ms)} earlier.",
             f"- Within the year before completion (0 .. 12 months): {sum(0 <= m <= 12 for m in ms)} of {n}.", "",
             "| Route | n | median months before completion | inside the frozen window |", "|---|---|---|---|"]
    for lab, rs in sorted(by.items(), key=lambda x: -len(x[1])):
        xs = sorted(r["months_before_completion"] for r in rs)
        lines.append(f"| {lab} | {len(rs)} | {xs[len(xs) // 2]:.1f} | {sum(r['inside'] for r in rs)} |")
    lines += ["", "Reading: the frozen window passed its small pre-registered test (3 of 4 dated calls, round 2), but on 50 purchases found "
              "tonight most came later, especially orders inside a club (framework or DPS), which are decided close to opening. "
              "The rule stays frozen; a later, wider window needs its own frozen test.", "",
              f"Splits: {sum(r['split'] == 'train' for r in rows)} practice, {sum(r['split'] == 'test' for r in rows)} exam buildings."]
    open(os.path.join(HERE, "st02_window_check.md"), "w").write("\n".join(lines) + "\n")
    json.dump(rows, open(os.path.join(HERE, "st02_window_check.json"), "w"), ensure_ascii=False, indent=1)
    print("\n".join(lines[4:9]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
