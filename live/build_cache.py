#!/usr/bin/env python3
"""Record a replayable run by running the real pipeline offline.

The evidence JSON files (made by extract_evidence.py) stand in for the model's output; the snapshots under
cases/sources/ are the pages; a saved buying-route JSON (from buying_route.py --json) stands in for Hilma.
Every step after that (quote check, window, light, route verdict) is the same code the live page runs.

    python live/build_cache.py --id noodi --title "Noodi Research Hub, Tampere" --project "Noodi Research Hub" \
        --buyer "Tampereen korkeakoulusäätiö sr" --as-of 2024-05-07 \
        --evidence cases/evidence/ev_noo_*.json --route cases/evidence/route_tampere_uni.json

Optional: --case cases/x.json --prediction pre_x  adds what happened afterwards (the case file's outcome) as 'hindsight'.
--industry lab_equipment  builds the run with that industry's CPV, window rule and supplier profile (industries/<id>.yaml); the route
file must have been fetched with the matching CPV:  python buying_route.py --buyer "..." --cpv 38 --as-of 2024-05-07 --json
Add a run to the page by building it, then committing live/cache/<id>.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import io_cache  # noqa: E402
import pipeline  # noqa: E402
import route_v3  # noqa: E402

CACHE_DIR = os.path.join(HERE, "cache")


def build(case_id: str, title: str, project: str, buyer: str, as_of: dt.date, evidence_paths: list[str], route_path: str,
          case_path: str | None = None, prediction: str | None = None, industry: str = pipeline.DEFAULT_INDUSTRY) -> dict:
    records = [io_cache.load_json(p) for p in sorted(evidence_paths)]
    route = io_cache.load_json(route_path)
    hindsight = None
    if case_path and prediction:
        case = io_cache.load_json(case_path)
        for o in case.get("outcomes", []):
            if o["prediction_id"] == prediction:
                hindsight = {"what": "What actually happened (from the case file, known only after the prediction date)",
                             "status": o["status"], "first_published_at": o.get("first_published_at"), "lead_days": o.get("lead_days"),
                             "matched_notice_refs": o.get("matched_notice_refs", []), "checked_at": o.get("checked_at"),
                             "verified_by_human": o.get("verified_by_human", False)}
    events, result = [], None
    gen = pipeline.run_pipeline(project, buyer, None, as_of, finder=io_cache.cached_finder(records, as_of),
                                reader=io_cache.cached_reader(records), router=route_v3.wrap(io_cache.cached_router(route), project, industry), hindsight=hindsight, industry=industry)
    for e in gen:
        if "result" in e:
            result = e["result"]
        else:
            e["data"] = {**e["data"]}
            events.append(e)
    if result is None:
        raise SystemExit(f"{case_id}: the pipeline produced no result; last event: {events[-1] if events else None}")
    # honest labelling of the find step: replay reads the case file, it does not search the web
    for e in events:
        if e["step"] == "find" and e["status"] == "done":
            e["detail"] = "Replay: these are the sources saved with the case (cached from the original search). " + e["detail"]
    return {"meta": {"id": case_id, "title": title, "project": project, "buyer": buyer, "made_as_of": as_of.isoformat(),
                     "built_at": dt.date.today().isoformat(), "evidence_files": [os.path.relpath(p, os.path.dirname(HERE)) for p in sorted(evidence_paths)],
                     "route_file": os.path.relpath(route_path, os.path.dirname(HERE)), "industry": industry,
                     **({"case_file": os.path.relpath(case_path, os.path.dirname(HERE)), "prediction": prediction} if hindsight else {})},
            "events": events, "result": result}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--id", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--project", required=True)
    ap.add_argument("--buyer", required=True)
    ap.add_argument("--as-of", required=True)
    ap.add_argument("--evidence", nargs="+", required=True, help="evidence JSON files (globs ok)")
    ap.add_argument("--route", required=True)
    ap.add_argument("--case")
    ap.add_argument("--prediction")
    ap.add_argument("--industry", default=pipeline.DEFAULT_INDUSTRY, help="industries/<id>.yaml: CPV, window rule, supplier profile, status (default furniture)")
    ap.add_argument("--out-dir", default=CACHE_DIR)
    a = ap.parse_args(argv)
    paths = sorted({p for g in a.evidence for p in glob.glob(g)})
    run = build(a.id, a.title, a.project, a.buyer, dt.date.fromisoformat(a.as_of), paths, a.route, a.case, a.prediction, a.industry)
    os.makedirs(a.out_dir, exist_ok=True)
    out = os.path.join(a.out_dir, f"{a.id}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(run, f, ensure_ascii=False, indent=1)
        f.write("\n")
    r = run["result"]
    print(f"{a.id} [{a.industry}]: window {r['window']['earliest']}..{r['window']['latest']}  light {r['light']}  route {r['buying_route']['route']}  "
          f"quotes {r['quote_check']['verified']}/{r['quote_check']['total']} verified -> {out}")
    for c in r["caveats"]:
        print("  caveat:", c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
