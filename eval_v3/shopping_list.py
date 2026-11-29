#!/usr/bin/env python3
"""The shopping list of a new building (development, nothing frozen): which product groups get calls that NAME the building, and when.

    python -m eval_v3.shopping_list            # writes eval_v3/shopping_list.json, shopping_list.md, shopping_list_sample.json

Units: the 134 buildings in eval_v3/units.json and the 5 hospitals in cases/hospital_equipment_cases.json.
Name rule (readable): a Hilma notice counts for a building if its title or description contains the building's distinctive name stem
(a word of the building's name or aliases of 5+ letters that is not a generic word, the municipality or the buyer), and it is published
by one of the building's buyers (owner/user IDs) or its text also names the municipality. Period: 6 months before the first construction
notice (or 36 months before completion) to 24 months after completion, capped at 2026-11-28. One unit per procedure (its first notice).
Product group: the first CPV code of the notice.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import re
import statistics
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, "route_test")):
    sys.path.insert(0, p)
import hilma_cache  # noqa: E402,F401
import buying_route as br  # noqa: E402
from eval_v3 import pipeline as P  # noqa: E402

CAP = dt.date(2026, 11, 28)
GENERIC = re.compile(r"^(koulu|peruskoul|lukio|päiväko|paivako|varhaiskasv|kirjasto|sairaal|terveys|terveyskesk|hyvinvointi|palolaitos|paloasem|pelastus|"
                     r"rakennu|uudisrak|laajenn|peruskorj|perusparan|kampu|monitoim|talon|hoiva|palvelu|keskus|asema|kunnan|kaupun|hankin|urakk|"
                     r"alakoul|yläkoul|ylakoul|ammattio|opisto|koulutu|sote|yksik|tehoste|osasto|ryhmäko|asumis|uuden|uusi|vanha|ensikerta|"
                     r"kalust|vaihe|lisärak|yhtenäis|perusope|esiope|lasten|nuorten|nuoriso|psykiat|kunta|liikunta|urheilu|hallin|halli|"
                     r"virasto|toimitil|kiinteis|tilapalv|senaatti|yliopisto|korkeak|yhteis|pohjois|etelä|itä|länsi|keski)")
TYPEW = r"(koulu|päiväko|paivako|kirjasto|sairaal|pelastusasem|paloasem|kampu|monitoimitalo|lukio|terveysasem|terveyskesk|hoivako|palvelutalo|talo|skola|daghem|bibliotek)"
GROUPS = [("3922", "kitchen"), ("39", "furniture"), ("30", "IT"), ("48", "IT"), ("32", "AV and telecom"), ("33", "medical"),
          ("38", "lab"), ("37", "sports and play"), ("44", "fittings and materials"), ("45", "construction works"), ("71", "design services")]


def group(cpv: str) -> str:
    c = (cpv or "").split(",")[0].strip()
    return next((g for pre, g in GROUPS if c.startswith(pre)), "other")


def stems(names, exclude) -> list[str]:
    out = []
    for n in names:
        for w in re.findall(r"[a-zåäöA-ZÅÄÖ][a-zåäöA-ZÅÄÖ\-]{4,}", n or ""):
            lw = w.lower()
            if GENERIC.match(lw) or any(lw.startswith(e[:5]) for e in exclude if len(e) >= 5):
                continue
            s = lw[:max(5, len(lw) - 2)]
            if s not in out:
                out.append(s)
    return out[:3]


def search(stem: str, a: dt.date, b: dt.date) -> list[dict]:
    out, skip = [], 0
    while skip < 300:
        v = br.search({"search": f"{stem}*", "searchFields": "titleFi,descriptionFi", "queryType": "full", "select": P.SEL,
                       "filter": f"datePublished ge {a}T00:00:00Z and datePublished le {b}T23:59:59Z and isCancelled eq false",
                       "orderby": "datePublished asc", "top": 100, "skip": skip})
        out += v
        skip += 100
        if len(v) < 100:
            break
    return out


def units() -> list[dict]:
    us = []
    for u in json.load(open(os.path.join(HERE, "units.json"))):
        comp = dt.date.fromisoformat(u["completion"]["date"])
        cons = [c.get("date") for c in u.get("construction_notices") or [] if c.get("date")]
        start = min(([dt.date.fromisoformat(min(cons)[:10]) - dt.timedelta(days=183)] if cons else [])
                    + [comp - dt.timedelta(days=36 * 30)])
        us.append({"unit_id": u["unit_id"], "name": u["name"], "names": [u["name"]] + list(u.get("aliases") or []),
                   "type": u.get("building_type") or "other", "municipality": u.get("municipality") or "",
                   "ids": list(dict.fromkeys(list(u.get("owner_ids") or []) + list(u.get("user_ids") or []))),
                   "buyer_names": u.get("buyer_names") or [], "completion": comp, "start": start})
    for c in json.load(open(os.path.join(ROOT, "cases", "hospital_equipment_cases.json"))):
        comp = (c.get("completion") or {}).get("date")
        if not comp:
            continue
        comp = dt.date.fromisoformat(comp[:10])
        us.append({"unit_id": "hospital_" + re.sub(r"\W+", "_", c["hospital"].lower())[:30], "name": c["hospital"],
                   "names": [c.get("token") or c["hospital"]], "type": "hospital", "municipality": "", "ids": [],
                   "buyer_names": [c.get("buyer") or ""], "completion": comp, "start": comp - dt.timedelta(days=36 * 30)})
    return us


def main() -> int:
    rows, per_unit = [], {}
    for u in units():
        excl = [w.lower() for w in re.findall(r"[a-zåäöA-ZÅÄÖ]{5,}", " ".join([u["municipality"]] + u["buyer_names"]))]
        st = stems(u["names"], excl)
        per_unit[u["unit_id"]] = {"type": u["type"], "stems": st, "completion": u["completion"].isoformat()}
        if not st:
            continue
        a, b = u["start"], min(CAP, u["completion"] + dt.timedelta(days=730))
        seen = {}
        for s in st:
            for n in search(s, a, b):
                text = f"{n.get('titleFi') or ''} {n.get('descriptionFi') or ''}".lower()
                if s not in text:
                    continue
                # tightened rule (gate 1 failed on place names): the name must appear as a phrase with a building word,
                # unless the name itself contains one (e.g. "siltasairaala")
                if not re.search(TYPEW, s) and not re.search(rf"{re.escape(s)}\w*\s+(?:[\w\-]+\s+){{0,2}}?{TYPEW}", text):
                    continue
                own = n.get("organisationNationalRegistrationNumber") in u["ids"]
                muni = bool(u["municipality"]) and u["municipality"].lower()[:5] in text + " " + (n.get("organisationNameFi") or "").lower()
                if not (own or muni or u["type"] == "hospital"):
                    continue
                key = n.get("procedureId") if n.get("procedureId") not in (None, "0", 0) else n["id"]
                if key not in seen or n["datePublished"] < seen[key]["datePublished"]:
                    seen[key] = dict(n, _stem=s)
        for n in seen.values():
            d = dt.date.fromisoformat(n["datePublished"][:10])
            rows.append({"unit_id": u["unit_id"], "type": u["type"], "building": u["name"], "stem": n["_stem"],
                         "notice": n["id"], "url": P.notice_url(n), "date": d.isoformat(), "mainType": n.get("mainType"),
                         "buyer": n.get("organisationNameFi"), "title": (n.get("titleFi") or "")[:140], "cpv": (n.get("cpvCodes") or "")[:30],
                         "group": group(n.get("cpvCodes") or ""), "months_before_completion": round((u["completion"] - d).days / 30.44, 1)})
    json.dump(rows, open(os.path.join(HERE, "shopping_list.json"), "w"), ensure_ascii=False, indent=1)
    sample_pool = [r for r in rows if r["group"] not in ("construction works", "design services")]
    random.Random(29).shuffle(sample_pool)
    json.dump(sample_pool[:30], open(os.path.join(HERE, "shopping_list_sample.json"), "w"), ensure_ascii=False, indent=1)
    # tables
    by = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by[r["type"]][r["group"]].append(r)
    n_units = defaultdict(int)
    for v in per_unit.values():
        n_units[v["type"]] += 1
    lines = ["# The shopping list of a new building (development)", "",
             "Generated by `python -m eval_v3.shopping_list`; name rule and period in its docstring. Months are relative to completion "
             "(positive = before it opens).", ""]
    for t in sorted(by, key=lambda t: -n_units[t]):
        lines += [f"## {t.replace('_', ' ')} ({n_units[t]} buildings)", "", "| Product group | Buildings with a named call | Calls | Months before opening: median (middle half) |", "|---|---|---|---|"]
        for g, rs in sorted(by[t].items(), key=lambda x: -len({r['unit_id'] for r in x[1]})):
            ms = sorted(r["months_before_completion"] for r in rs)
            q = lambda p: ms[min(len(ms) - 1, int(p * len(ms)))]
            lines.append(f"| {g} | {len({r['unit_id'] for r in rs})} | {len(rs)} | {statistics.median(ms):+.1f} ({q(.25):+.1f} .. {q(.75):+.1f}) |")
        lines.append("")
    open(os.path.join(HERE, "shopping_list.md"), "w").write("\n".join(lines) + "\n")
    print(f"units {len(per_unit)}, with stems {sum(1 for v in per_unit.values() if v['stems'])}, named calls {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
