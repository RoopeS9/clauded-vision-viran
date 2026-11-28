#!/usr/bin/env python3
"""Route test: for every building fit-out furniture purchase in Hilma, predict the route one year earlier and compare.

  python route_test/run_route_test.py --period dev    # awards published 2023-08-01..2024-12-31 (rule may be changed)
  python route_test/run_route_test.py --period test   # awards published 2025-01-01..2026-11-28 (frozen rule, run once)

Writes route_test/results_<period>.json and .md. Protocol: route_test/PROTOCOL.md.
"""
from __future__ import annotations
import argparse, collections, datetime as dt, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
import buying_route as br
import hilma_cache  # noqa: F401  (retry + disk cache)
from label_route import label
from route_predict import predict, SEL

PERIODS = {"dev": ("2023-08-01", "2024-12-31"), "test": ("2025-01-01", "2026-11-28")}
LEAD_DAYS = 365
FIT = re.compile(r"ensikal|ensikertais|irtokalust|uudisrakennu|monitoimitalo|koulu|päiväkoti|kirjasto|sairaala|kampus|asema\b|talon\b|rakennuksen", re.I)
CENTRAL = re.compile(r"hansel|kuntahankinnat|sarastia|tuomi logistiikka|monetra|sansia|hankintakeskus|hankintapalvelu", re.I)
ROUTES = ["OPEN", "DPS", "FRAMEWORK"]


def population(a: str, b: str) -> list[dict]:
    out, skip = [], 0
    while True:
        v = br.search({"search": "39*", "searchFields": "cpvCodes", "queryType": "full", "select": SEL + ",noticeResultTotalAmount,winnerOrganisations",
                       "filter": f"mainType eq 'ContractAwardNotices' and datePublished ge {a}T00:00:00Z and datePublished le {b}T23:59:59Z and isCancelled eq false",
                       "orderby": "datePublished asc", "top": 100, "skip": skip})
        out += v; skip += 100
        if len(v) < 100: break
    seen, keep = set(), []
    for n in out:
        if not br.is_product(n, "39") or not FIT.search(n.get("titleFi") or "") or CENTRAL.search(n.get("organisationNameFi") or ""):
            continue
        if n.get("procedureId") in seen: continue
        seen.add(n.get("procedureId")); keep.append(n)
    return keep


def main() -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--period", choices=PERIODS, required=True); args = ap.parse_args()
    br.load_env(); a, b = PERIODS[args.period]
    pop = population(a, b)
    rows = []
    for i, n in enumerate(pop):
        award = dt.date.fromisoformat(n["datePublished"][:10]); as_of = award - dt.timedelta(days=LEAD_DAYS)
        truth = label(n)  # the outcome may use everything published (it is the answer, not an input)
        p = predict([n["organisationNationalRegistrationNumber"]], as_of, exclude_procedure=n.get("procedureId"))
        rows.append({"notice": n["id"], "url": f"https://www.hankintailmoitukset.fi/fi/public/procedure/{n.get('procedureId')}/enotice/{n['id'].split('-')[-1]}/",
                     "award_published": award.isoformat(), "as_of": as_of.isoformat(), "buyer": n.get("organisationNameFi"),
                     "buyer_id": n.get("organisationNationalRegistrationNumber"), "title": n.get("titleFi"), "value_eur": n.get("noticeResultTotalAmount"),
                     "truth": truth["route"], "truth_basis": truth["basis"], "own_framework": truth.get("own_framework", False),
                     "v1": p["v1"], "v2": p["v2"], "why_v2": p["why"], "evidence": p["evidence"]})
        print(f"{i+1}/{len(pop)} {truth['route']:9s} v1 {p['v1']:9s} v2 {p['v2']:9s} {n.get('organisationNameFi','')[:30]:30s} {n.get('titleFi','')[:60]}", flush=True)
    json.dump({"period": args.period, "range": [a, b], "lead_days": LEAD_DAYS, "rows": rows}, open(os.path.join(HERE, f"results_{args.period}.json"), "w"), ensure_ascii=False, indent=1)
    md = [f"# Route test, {args.period} period ({a} to {b})", "", f"n = {len(rows)} fit-out furniture purchases; prediction made {LEAD_DAYS} days before the award notice.", ""]
    truth = collections.Counter(r["truth"] for r in rows)
    md += ["Actual routes: " + ", ".join(f"{k} {truth[k]}" for k in ROUTES), ""]
    md += ["| Predictor | Correct | Accuracy | DPS caught | DPS predicted, right | Said UNCLEAR |", "|---|---|---|---|---|---|"]
    for name, f in [("Always OPEN (baseline)", lambda r: "OPEN"), ("v1 (own notices)", lambda r: r["v1"]), ("v2 (+ past call-offs)", lambda r: r["v2"])]:
        ok = sum(f(r) == r["truth"] for r in rows)
        dps = [r for r in rows if r["truth"] == "DPS"]; pd_ = [r for r in rows if f(r) == "DPS"]
        md.append(f"| {name} | {ok}/{len(rows)} | {ok/len(rows):.0%} | {sum(f(r)=='DPS' for r in dps)}/{len(dps)} | {sum(r['truth']=='DPS' for r in pd_)}/{len(pd_)} | {sum(f(r)=='UNCLEAR' for r in rows)} |")
    md += ["", "Confusion, v2 (rows = actual, columns = predicted):", "", "| actual \\ predicted | OPEN | DPS | FRAMEWORK | UNCLEAR |", "|---|---|---|---|---|"]
    for t in ROUTES:
        c = collections.Counter(r["v2"] for r in rows if r["truth"] == t)
        md.append(f"| {t} | {c['OPEN']} | {c['DPS']} | {c['FRAMEWORK']} | {c['UNCLEAR']} |")
    open(os.path.join(HERE, f"results_{args.period}.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md)); return 0


if __name__ == "__main__":
    sys.exit(main())
