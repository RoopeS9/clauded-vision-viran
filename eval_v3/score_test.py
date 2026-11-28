#!/usr/bin/env python3
"""eval_v3 test scoring (eval_v3/PROTOCOL.md, "Metrics"). Committed with the frozen rules, before the test run.

Inputs
  eval_v3/test_run/predictions.json (and predictions_run2.json if a second run happened: scored and reported separately)
  eval_v3/truth/test/<unit_id>.json              building truths (night label format)
  eval_v3/truth/test/retender_<retender_id>.json re-tender truths:
      {retender_id, label: RETENDERED | NOT_RETENDERED_YET | UNKNOWN, new_call_date|null, evidence[...], notes}

Definitions (fixed here, before any test truth exists)
  1. Precision per predicted class = right / predicted, over units whose truth is a route label. Truth UNKNOWN / NOT_YET units
     are counted and listed, never in a denominator. USER_BOUGHT and SMALL_DIRECT truths are scored (a prediction can't match
     them, so they count against every committed class).
  2. Commitment = share of units (all n) where the predictor said anything other than UNKNOWN; UNKNOWN share alongside.
  3. Coverage check: "yes" is right if the truth is DPS or FRAMEWORK_CALL_OFF; "no" is right if the truth is any other route
     label; "possible" is reported as the share of its units whose truth was a call-off (no right/wrong).
  4. Re-tender timing: over eligible units (predicted_class not NOT_ELIGIBLE) with truth RETENDERED, the share with
     new_call_date inside [window_start, window_end]; misses as days early/late. NOT_RETENDERED_YET with today past the window
     counts as a miss (late); today inside or before the window is "not yet scorable". Also reported for all units.
  5. Silent buildings = truth is a route label other than OPEN. Explained = v3 equals the truth. Always-OPEN explains 0 of them.
  6. v3 vs v2 vs always-OPEN: accuracy on the same scored units (UNKNOWN prediction = wrong), plus each one's precision table.
  Leak check: if a prediction's evidence cites the truth's own notice/procedure, the unit is flagged and scored both ways.
  Intervals: Wilson 95 %.
Pass criteria (PROTOCOL): (1) v3 precision on DPS and FRAMEWORK_CALL_OFF >= 0.6 each, if >= 5 predictions of that class;
  (2) v3 explains more silent test buildings than always-OPEN; (3) windows contain >= half of the observed re-tender calls.

Usage: python3 -m eval_v3.score_test [--run predictions.json] [--md]   (prints JSON; --md prints the RESULTS table block)
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import math
import os
import re
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROUTES = ["OPEN", "DPS", "FRAMEWORK_CALL_OFF", "INSIDE_CONSTRUCTION_CONTRACT", "LEASE_OR_LIFECYCLE", "USER_BOUGHT", "SMALL_DIRECT"]
CALLOFF = {"DPS", "FRAMEWORK_CALL_OFF"}
NOT_SCORED = {"UNKNOWN", "NOT_YET"}
TODAY = dt.date.today().isoformat()


def wilson(k: int, n: int) -> list[float] | None:
    if not n:
        return None
    z, p = 1.96, k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 2), round(min(1, c + h), 2)]


def frac(k, n):
    return {"k": k, "n": n, "p": round(k / n, 2) if n else None, "ci95": wilson(k, n)}


def label_of(t: dict) -> str:
    lab = str(t.get("label") or "UNKNOWN").split()[0].strip()
    return lab if lab in set(ROUTES) | NOT_SCORED else "UNKNOWN"


def truth_ids(t: dict) -> tuple[set, set]:
    txt = json.dumps(t, ensure_ascii=False)
    return ({p for p in re.findall(r"procedure/(\d+)/", txt) if int(p)},
            set(re.findall(r"\b(?:EF|OLD)-\d+\b|\b20\d\d-\d{6}\b", txt)))


def leaked(row: dict, t: dict) -> bool:
    procs, notes = truth_ids(t)
    ev = json.dumps(row.get("v3_evidence") or [], ensure_ascii=False)
    return any(f"procedure/{p}/" in ev for p in procs) or any(n in ev for n in notes)


def precision_table(rows, key):
    out = {}
    for cls in sorted({r[key] for r in rows}):
        sel = [r for r in rows if r[key] == cls]
        out[cls] = frac(sum(r[key] == r["truth"] for r in sel), len(sel))
    return out


def score_buildings(preds: list[dict], truths: dict[str, dict]) -> dict:
    rows, missing = [], []
    for p in preds:
        t = truths.get(p["unit_id"])
        if t is None:
            missing.append(p["unit_id"]); continue
        rows.append(dict(p, truth=label_of(t), leak=leaked(p, t)))
    scored = [r for r in rows if r["truth"] not in NOT_SCORED]
    n_all = len(preds)
    res = {"n_units": n_all, "n_with_truth": len(rows), "missing_truth": missing,
           "truth_counts": dict(Counter(r["truth"] for r in rows)),
           "not_scored": [{"unit_id": r["unit_id"], "truth": r["truth"], "v3": r["v3"]} for r in rows if r["truth"] in NOT_SCORED],
           "n_scored": len(scored)}
    for key in ("v3", "v2", "baseline"):
        res[f"precision_{key}"] = precision_table([r for r in scored if r[key] != "UNKNOWN"], key)
        res[f"accuracy_{key}"] = frac(sum(r[key] == r["truth"] for r in scored), len(scored))
        res[f"commitment_{key}"] = frac(sum(p.get(key) not in ("UNKNOWN", "ERROR") for p in preds), n_all)
    res["unknown_share_v3"] = frac(sum(p.get("v3") == "UNKNOWN" for p in preds), n_all)
    # coverage check
    cov = defaultdict(list)
    for r in scored:
        cov[(r.get("coverage") or {}).get("covered", "-")].append(r)
    res["coverage"] = {
        "yes": frac(sum(r["truth"] in CALLOFF for r in cov["yes"]), len(cov["yes"])),
        "no": frac(sum(r["truth"] not in CALLOFF for r in cov["no"]), len(cov["no"])),
        "possible_calloff_share": frac(sum(r["truth"] in CALLOFF for r in cov["possible"]), len(cov["possible"])),
        "decided_accuracy": frac(sum(r["truth"] in CALLOFF for r in cov["yes"]) + sum(r["truth"] not in CALLOFF for r in cov["no"]),
                                 len(cov["yes"]) + len(cov["no"]))}
    silent = [r for r in scored if r["truth"] != "OPEN"]
    res["silent"] = {"n": len(silent), "v3_explained": frac(sum(r["v3"] == r["truth"] for r in silent), len(silent)),
                     "v2_explained": frac(sum(r["v2"] == r["truth"] for r in silent), len(silent)),
                     "always_open_explained": frac(0, len(silent))}
    res["leaks"] = [r["unit_id"] for r in rows if r["leak"]]
    if res["leaks"]:
        clean = [r for r in scored if not r["leak"]]
        res["accuracy_v3_without_leaks"] = frac(sum(r["v3"] == r["truth"] for r in clean), len(clean))
    pc = {}
    for cls in ("DPS", "FRAMEWORK_CALL_OFF"):
        t = res["precision_v3"].get(cls)
        pc[cls] = None if not t or t["n"] < 5 else t["p"] >= 0.6
    res["pass_1_calloff_precision"] = pc
    res["pass_2_silent"] = res["silent"]["v3_explained"]["k"] > 0
    res["rows"] = [{k: r.get(k) for k in ("unit_id", "name", "as_of", "truth", "v3", "v3_rule", "v2", "leak")} |
                   {"covered": (r.get("coverage") or {}).get("covered")} for r in rows]
    return res


def score_retenders(preds: list[dict], truths: dict[str, dict]) -> dict:
    def one(sel):
        inside, misses, notyet, unknown = 0, [], [], []
        obs = 0
        for p in sel:
            t = truths.get(p["retender_id"]) or {}
            lab = (t.get("label") or "UNKNOWN").strip()
            ws, we = p.get("window_start"), p.get("window_end")
            if lab == "RETENDERED" and t.get("new_call_date") and ws and we:
                obs += 1
                d = t["new_call_date"][:10]
                if ws <= d <= we:
                    inside += 1
                else:
                    off = (dt.date.fromisoformat(d) - dt.date.fromisoformat(ws if d < ws else we)).days
                    misses.append({"retender_id": p["retender_id"], "call": d, "window": [ws, we], "days_off": off})
            elif lab == "NOT_RETENDERED_YET" and we and TODAY > we:
                obs += 1
                misses.append({"retender_id": p["retender_id"], "call": None, "window": [ws, we], "days_off": "late (none yet)"})
            elif lab == "NOT_RETENDERED_YET":
                notyet.append(p["retender_id"])
            else:
                unknown.append(p["retender_id"])
        return {"n": len(sel), "observed": obs, "inside": frac(inside, obs), "misses": misses, "not_yet_scorable": notyet,
                "unknown": unknown}
    elig = [p for p in preds if p.get("predicted_class") not in ("NOT_ELIGIBLE", "NO_PREDICTION", "ERROR")]
    res = {"eligible": one(elig), "all": one([p for p in preds if p.get("window_start")]),
           "class_counts": dict(Counter(p.get("predicted_class") for p in preds)),
           "by_class": {c: one([p for p in elig if p.get("predicted_class") == c]) for c in sorted({p.get("predicted_class") for p in elig})}}
    ins = res["eligible"]["inside"]
    res["pass_3_windows"] = None if not ins["n"] else ins["k"] * 2 >= ins["n"]
    return res


def load_truths():
    b, r = {}, {}
    for fn in glob.glob(os.path.join(HERE, "truth", "test", "*.json")):
        d = json.load(open(fn))
        base = os.path.basename(fn)[:-5]
        if base.startswith("retender_"):
            r[d.get("retender_id") or base[len("retender_"):]] = d
        else:
            b[d.get("unit_id") or base] = d
    return b, r


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=os.path.join(HERE, "test_run", "predictions.json"))
    ap.add_argument("--md", action="store_true")
    a = ap.parse_args(argv)
    run = json.load(open(a.run))
    bt, rt = load_truths()
    res = {"run": run.get("run"), "frozen": run.get("frozen"), "started_utc": run.get("started_utc"),
           "buildings": score_buildings(run["buildings"], bt), "retenders": score_retenders(run["retenders"], rt)}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
