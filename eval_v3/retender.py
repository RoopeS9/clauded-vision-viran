#!/usr/bin/env python3
"""Re-tender units: buyers' OWN furniture framework/DPS set-ups whose contract period ends 2024-01..2026-10 (award notices with the
framework/DPS flag, furniture CPV 391x or furniture word in title, not a central purchasing body). Looks only at the set-up
notice and its stated period, never at what was bought or tendered afterwards. Writes eval_v3/retender_units.json."""
from __future__ import annotations
import collections, datetime as dt, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "route_test")); sys.path.insert(0, HERE)
import buying_route as br
import hilma_cache  # noqa: F401
from population import fetch_xml, xml_period, CENTRAL, link
from split import forced_ids, buyer_split, norm_id
br.load_env()
SEL = br.FIELDS + ",procedureId,linkedNotices"


def harvest():
    out = {}
    d = dt.date(2019, 1, 1)
    while d <= dt.date(2026, 11, 28):
        e = d + dt.timedelta(days=30); skip = 0
        for flag in ("includesFrameworkAgreement", "includesDynamicPurcharingSystem"):
            skip = 0
            while True:
                v = br.search({"search": "39*", "searchFields": "cpvCodes", "queryType": "full", "select": SEL, "top": 100, "skip": skip, "orderby": "datePublished asc",
                               "filter": f"mainType eq 'ContractAwardNotices' and {flag} eq true and datePublished ge {d}T00:00:00Z and datePublished le {e}T23:59:59Z"})
                for n in v: out[n["id"]] = n
                skip += 100
                if len(v) < 100: break
        d = e + dt.timedelta(days=1)
    return out


def main() -> int:
    notes = harvest(); print("flagged furniture-CPV award notices:", len(notes), flush=True)
    forced = forced_ids(); rows, seen, st = [], set(), collections.Counter()
    for n in sorted(notes.values(), key=lambda n: n["datePublished"]):
        nm = n.get("organisationNameFi") or ""
        if not br.is_product(n, "39"): st["not_furniture"] += 1; continue
        if CENTRAL.search(nm): st["central_body"] += 1; continue
        if n.get("isCancelled"): st["cancelled"] += 1; continue
        bid = norm_id(n.get("organisationNationalRegistrationNumber"))
        if not bid: continue
        key = (bid, n.get("procedureId") if str(n.get("procedureId")) not in ("0", "None") else n["id"])
        if key in seen: continue
        pub = dt.date.fromisoformat(n["datePublished"][:10]); basis = None
        if n["id"].startswith("EF-"):
            x = fetch_xml(n["id"]); pp = xml_period(x, pub) if x else []
            ends = [p for p in pp if not p.get("weak")]
            if ends:
                p = max(ends, key=lambda p: p["end"]); start, end, basis = p["start"] or pub.isoformat(), p["end"], "eForms " + p["field"] + ": " + p["snippet"][:120]
        if basis is None:
            a, b, bs = br.period(n); start, end, basis = a.isoformat(), b.isoformat(), bs
        if not (dt.date(2024, 1, 1) <= dt.date.fromisoformat(end) <= dt.date(2026, 10, 31)): st["end_outside_2024-01..2026-10"] += 1; continue
        seen.add(key)
        kind = "DPS" if n.get("includesDynamicPurcharingSystem") else "framework"
        rows.append({"retender_id": f"{bid}_{n['id']}", "buyer_id": bid, "buyer_name": nm, "framework_notice": n["id"], "url": link(n), "published": n["datePublished"][:10],
                     "title": n.get("titleFi"), "kind": kind, "start": start, "end": end, "end_basis": basis, "end_is_assumed": basis.startswith("assumed"),
                     "split": buyer_split(bid, forced)})
        st["kept"] += 1
    json.dump(rows, open(f"{HERE}/retender_units.json", "w"), ensure_ascii=False, indent=1)
    c = collections.Counter(r["split"] for r in rows)
    print(dict(st), dict(c), "assumed-end:", sum(r["end_is_assumed"] for r in rows)); return 0


if __name__ == "__main__":
    sys.exit(main())
