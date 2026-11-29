#!/usr/bin/env python3
"""Re-score exam A (frozen predictions, unchanged) with the collector's truths added. Rule fixed before the collector ran on test:

    truth = the agents' label if it is a route label, else the collector's ACCEPTED label (route label + quote found word for word
            in the fetched source + the source names the building), else UNKNOWN.

Both scores are reported: the original (agents only, RESULTS.md) and this one. Predictions are read from
eval_v3/test_run/predictions.json; nothing is re-run.

    python -m eval_v3.rescore_with_collector
"""
from __future__ import annotations

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from eval_v3.score_test import NOT_SCORED, label_of, score_buildings  # noqa: E402


def merged_truths() -> tuple[dict, dict]:
    out, src = {}, {}
    for p in glob.glob(os.path.join(HERE, "truth", "test", "*.json")):
        if os.path.basename(p).startswith(("retender_", "log_")):
            continue
        d = json.load(open(p))
        out[d["unit_id"]] = d
        src[d["unit_id"]] = "agents"
    for p in glob.glob(os.path.join(HERE, "truth", "collector", "test", "*.json")):
        c = json.load(open(p))
        uid = c["unit_id"]
        if label_of(out.get(uid, {})) in NOT_SCORED | {"UNKNOWN"} and c.get("label") not in (None, "UNKNOWN"):
            out[uid] = c
            src[uid] = "collector"
    return out, src


def main() -> int:
    run = json.load(open(os.path.join(HERE, "test_run", "predictions.json")))
    truths, src = merged_truths()
    res = score_buildings(run["buildings"], truths)
    res["truth_source"] = {k: v for k, v in src.items() if v == "collector"}
    print(json.dumps({k: v for k, v in res.items() if k != "rows"} | {"rows": [r for r in res["rows"] if r["truth"] not in NOT_SCORED]},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
