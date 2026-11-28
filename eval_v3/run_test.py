#!/usr/bin/env python3
"""eval_v3 single test run (eval_v3/PROTOCOL.md, "One test run").

Runs the frozen rules once, as of each unit's prediction date, on
  - the test building units (units.json, split == "test"): route v3, route v2, always-OPEN, coverage check;
  - the test re-tender units (retender_units.json, split == "test"): predicted call window.
It writes eval_v3/test_run/predictions.json and nothing else. It looks at no test outcome: truths are investigated after it.

Guards
  - `--frozen <commit>` is required and the rule files must be identical to that commit, in HEAD and in the working tree.
  - It refuses to run if predictions.json exists. A second run needs `--second-run "<reason>"`; it writes
    predictions_run2.json and both runs are reported (PROTOCOL: "If anything is changed after the test run, both results are
    reported").
  - A unit that raises (e.g. a Hilma outage) is retried up to 3 times in the same run; the error and attempts are recorded.

Usage:  python3 -m eval_v3.run_test --frozen <hash>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

RULE_FILES = ["eval_v3/rules.py", "eval_v3/coverage.py", "eval_v3/retender_rules.py", "eval_v3/pipeline.py",
              "eval_v3/units.json", "eval_v3/retender_units.json", "eval_v3/split.json", "industries/furniture.yaml",
              "buying_route.py", "route_test/route_predict.py", "route_test/label_route.py"]
OUT_DIR = os.path.join(HERE, "test_run")


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def check_frozen(frozen: str) -> dict:
    full = git("rev-parse", frozen)
    head = git("rev-parse", "HEAD")
    present = [f for f in RULE_FILES if os.path.exists(os.path.join(ROOT, f))]
    changed_commit = subprocess.run(["git", "diff", "--quiet", full, "HEAD", "--", *present], cwd=ROOT).returncode != 0
    changed_tree = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *present], cwd=ROOT).returncode != 0
    if changed_commit or changed_tree:
        raise SystemExit(f"rule files differ from the frozen commit {full[:10]} (commit diff: {changed_commit}, working tree: {changed_tree})")
    return {"frozen": full, "head": head, "rule_files": present}


def _retry(fn, *a, **kw):
    errs = []
    for i in range(3):
        try:
            return fn(*a, **kw), errs
        except Exception as e:  # noqa: BLE001 - recorded, never hidden
            errs.append(f"attempt {i + 1}: {type(e).__name__}: {e}")
            time.sleep(5 * (i + 1))
    return None, errs + [traceback.format_exc(limit=3)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frozen", required=True, help="the eval_v3-frozen commit")
    ap.add_argument("--second-run", default=None, help="reason for a second run (both runs are reported)")
    a = ap.parse_args(argv)

    os.makedirs(OUT_DIR, exist_ok=True)
    first = os.path.join(OUT_DIR, "predictions.json")
    if os.path.exists(first) and not a.second_run:
        raise SystemExit("predictions.json exists: the test run has happened. A second run needs --second-run '<reason>'.")
    out_path = os.path.join(OUT_DIR, "predictions_run2.json") if a.second_run else first
    if a.second_run and os.path.exists(out_path):
        raise SystemExit("predictions_run2.json exists as well; no third run.")

    prov = check_frozen(a.frozen)
    from eval_v3 import rules as R
    from eval_v3 import retender_rules as RT

    units = [u for u in json.load(open(os.path.join(HERE, "units.json"))) if u.get("split") == "test"]
    rts = [r for r in json.load(open(os.path.join(HERE, "retender_units.json"))) if r.get("split") == "test"]
    started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    print(f"test run at {started}: {len(units)} building units, {len(rts)} re-tender units, frozen {prov['frozen'][:10]}", flush=True)

    rows = []
    for u in units:
        p, errs = _retry(R.predict_v3, u)
        row = {"unit_id": u["unit_id"], "name": u.get("name"), "building_type": u.get("building_type"),
               "municipality": u.get("municipality"), "as_of": u["prediction_date"], "completion": u.get("completion", {}).get("date"),
               "baseline": "OPEN", "errors": errs}
        if p is None:
            row.update({"v3": "ERROR", "v2": "ERROR"})
        else:
            row.update({"v3": p["route"], "v3_rule": p["rule"], "v3_why": p["why"], "v3_evidence": p["evidence"][:6],
                        "v2": p["v2_route"], "steps": p["steps"], "coverage": p["coverage"],
                        "construction_notices_read": [c["id"] for c in p["construction_notices_read"]]})
        rows.append(row)
        print(f"{u['unit_id'][:44]:44s} as_of={row['as_of']} v3={row['v3']:28s} v2={row['v2']:18s} "
              f"cov={(row.get('coverage') or {}).get('covered', '-')}", flush=True)

    rrows = []
    for r in rts:
        w, errs = _retry(RT.predict_window, r)
        rrows.append(dict(w or {"retender_id": r["retender_id"], "predicted_class": "ERROR"},
                          buyer_id=r.get("buyer_id"), buyer_name=r.get("buyer_name"), kind=r.get("kind"), errors=errs))
        print(f"{r['retender_id'][:44]:44s} {rrows[-1].get('predicted_class')} {rrows[-1].get('window_start')}..{rrows[-1].get('window_end')}", flush=True)

    res = {"run": "second" if a.second_run else "first", "second_run_reason": a.second_run, "started_utc": started,
           "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), **prov,
           "note": "Predictions only. No test outcome was looked at before this run; truths are investigated afterwards.",
           "buildings": rows, "retenders": rrows}
    json.dump(res, open(out_path, "w"), ensure_ascii=False, indent=1)
    from collections import Counter
    print("v3", dict(Counter(r["v3"] for r in rows)), "| v2", dict(Counter(r["v2"] for r in rows)),
          "| coverage", dict(Counter((r.get("coverage") or {}).get("covered") for r in rows)))
    print("wrote", os.path.relpath(out_path, ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
