#!/usr/bin/env python3
"""eval_v3 exam B (eval_v3/PROTOCOL_B.md): the frozen route rule on published furniture purchases by exam buyers.

    python -m eval_v3.exam_b --frozen 668550b

Builds the units, labels each with the frozen labeller, predicts with the frozen rules a year earlier, scores, writes
eval_v3/exam_b/results.json and RESULTS_B.md. Refuses to run twice or with changed rule files.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from eval_v3 import pipeline as P  # noqa: E402
from eval_v3 import rules as R  # noqa: E402
from eval_v3 import split as S  # noqa: E402
from eval_v3.run_test import check_frozen  # noqa: E402
from eval_v3.score_test import frac  # noqa: E402

br = P.br
OUT = os.path.join(HERE, "exam_b")
PERIOD = ("2023-01-01", "2026-11-28")
CENTRAL = re.compile(r"hansel|kuntahankinnat|sarastia|tuomi logistiikka|monetra|sansia|hankintakeskus|hankintapalvelu", re.I)
SCORED = ("OPEN", "DPS", "FRAMEWORK_CALL_OFF")


def awards(a: str, b: str) -> list[dict]:
    out, skip = [], 0
    while True:
        v = br.search({"search": "39*", "searchFields": "cpvCodes", "queryType": "full", "select": P.SEL,
                       "filter": f"mainType eq 'ContractAwardNotices' and datePublished ge {a}T00:00:00Z and datePublished le {b}T23:59:59Z and isCancelled eq false",
                       "orderby": "datePublished asc", "top": 100, "skip": skip})
        out += v
        skip += 100
        if len(v) < 100 or skip >= 100000:
            break
    return out


def units(log: Counter) -> list[tuple[dict, dict]]:
    forced = S.forced_ids()
    seen, keep = set(), []
    for n in awards(*PERIOD):
        log["awards_cpv39"] += 1
        d = (n.get("datePublished") or "")[:10]
        if not (PERIOD[0] <= d <= PERIOD[1]):
            log["outside_period"] += 1; continue
        bid = n.get("organisationNationalRegistrationNumber") or ""
        if not re.match(r"^\d{7}-\d$", S.norm_id(bid)):
            log["no_business_id"] += 1; continue
        if S.buyer_split(bid, forced) != "test":
            log["practice_buyer"] += 1; continue
        if CENTRAL.search(n.get("organisationNameFi") or ""):
            log["central_body"] += 1; continue
        if not P.product_match(n):
            log["not_furniture"] += 1; continue
        proc = n.get("procedureId") or n["id"]
        if proc in seen:
            log["same_procedure"] += 1; continue
        seen.add(proc)
        lab = P.label_purchase(n, as_of=None)
        if lab.get("own_framework_setup"):
            log["own_framework_setup"] += 1; continue
        keep.append((n, lab))
    return keep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--frozen", required=True)
    a = ap.parse_args(argv)
    os.makedirs(OUT, exist_ok=True)
    out_json = os.path.join(OUT, "results.json")
    if os.path.exists(out_json):
        raise SystemExit("exam B has already run (eval_v3/exam_b/results.json exists).")
    prov = check_frozen(a.frozen)
    started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    log = Counter()
    rows = []
    for n, lab in units(log):
        pub = dt.date.fromisoformat(n["datePublished"][:10])
        as_of = (pub - dt.timedelta(days=365)).isoformat()
        unit = {"unit_id": n["id"], "name": n.get("titleFi") or "", "building_type": "", "aliases": [],
                "owner_ids": [S.norm_id(n["organisationNationalRegistrationNumber"])], "user_ids": [],
                "buyer_names": [n.get("organisationNameFi") or ""], "construction_notices": [], "prediction_date": as_of}
        try:
            p = R.predict_v3(unit, as_of, exclude_procedure=n.get("procedureId"), exclude_notices=[n["id"]])
            err = None
        except Exception as e:  # noqa: BLE001 - recorded
            p, err = None, f"{type(e).__name__}: {e}"[:200]
        rows.append({"notice": n["id"], "url": P.notice_url(n), "published": n["datePublished"][:10], "as_of": as_of,
                     "buyer": n.get("organisationNameFi"), "buyer_id": unit["owner_ids"][0], "title": (n.get("titleFi") or "")[:140],
                     "truth": lab["label"], "truth_basis": lab.get("basis"), "building_class": R.building_class(unit),
                     "v3": p["route"] if p else "ERROR", "v3_rule": p["rule"] if p else None, "v3_why": (p["why"][:240] if p else err),
                     "v2": (p.get("v2_route") or "UNKNOWN") if p else "ERROR", "baseline": "OPEN",
                     "covered": p["coverage"]["covered"] if p else None})
        r = rows[-1]
        print(f"{r['published']} {r['buyer'][:30]:30s} truth={r['truth']:18s} v3={r['v3']:18s} v2={r['v2']:18s} {r['title'][:50]}", flush=True)

    scored = [r for r in rows if r["truth"] in SCORED]
    res = {"protocol": "eval_v3/PROTOCOL_B.md", "started_utc": started,
           "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), **prov,
           "population_log": dict(log), "n_units": len(rows), "truth_counts": dict(Counter(r["truth"] for r in rows)),
           "n_scored": len(scored)}
    for k in ("v3", "v2", "baseline"):
        res[f"accuracy_{k}"] = frac(sum(r[k] == r["truth"] for r in scored), len(scored))
        res[f"commitment_{k}"] = frac(sum(r[k] not in ("UNKNOWN", "ERROR") for r in scored), len(scored))
        res[f"precision_{k}"] = {c: frac(sum(r["truth"] == c for r in scored if r[k] == c), sum(r[k] == c for r in scored))
                                 for c in sorted({r[k] for r in scored})}
    res["recall_v3"] = {c: frac(sum(r["v3"] == c for r in scored if r["truth"] == c), sum(r["truth"] == c for r in scored)) for c in SCORED}
    res["pass_1"] = {c: (None if res["precision_v3"].get(c, {"n": 0})["n"] < 5 else res["precision_v3"][c]["p"] >= 0.6)
                     for c in ("DPS", "FRAMEWORK_CALL_OFF")}
    res["coverage_vs_truth"] = {cv: dict(Counter(r["truth"] for r in scored if r["covered"] == cv)) for cv in ("yes", "possible", "no")}
    res["rows"] = rows
    json.dump(res, open(out_json, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
