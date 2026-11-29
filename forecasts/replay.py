#!/usr/bin/env python3
"""Replay the past as a test: the Finnish forward recipe run "as of" 30 Nov 2025, scored against what was published after it.

Fixed here, committed before the first score (one run; `score` refuses if forecasts/replay_score.json exists):

As of AS_OF = 2025-11-30. Nothing published after AS_OF is used to make a forecast.
  Units: the forward list's population rules (forecasts/forward.py stage 1, itself the study's eval_v3/population.py rules) applied to
    Hilma construction notices published on or before AS_OF only; a unit's completion is read from those notices only (notice text or
    eForms contract period). Kept if the completion is after AS_OF and no later than 2029-12-31.
  No evidence finder: it cannot be limited to pages published before AS_OF, so the replay uses the notice date alone (the live forward
    list adds a finder-checked opening date; this replay tests the weaker, leak-free variant).
  Left out (window v2 was fitted or tested on them): units sharing a construction notice with a unit of eval_v3/st02_window_check.json;
    at scoring, a match that is one of the 32 purchases of eval_v3/window_v2_test.json is marked "in v2's test" and not counted.
  Window: the registry's window, v2 = completion - 12 .. 0 months. Door: the frozen v3 route (eval_v3/rules.py predict_v3) as of AS_OF.
  Name tokens: eval_v3/shopping_list.stems of the unit's name and aliases (no fallback); a unit without a token is "unscorable: no name".
Scoring (against Hilma, notices published AS_OF < date <= 2026-11-28):
  match = the first furniture notice (CPV 39 + the furniture title filter, plus CPV 39 notices without a Finnish title read from their XML)
    by the unit's buyer IDs whose title or description contains a name token.
  right  if the match is dated inside the window; early / late if before / after it.
  If no match: "still open" if the window has not ended by 2026-11-28; else "unscorable: club order" if the door is FRAMEWORK_CALL_OFF
    (a club order may never be published), else "miss".
  Report: N forecasts; K whose window had opened by 2026-11-28; of those, right / early / late / miss / unscorable / still open.

    python -m forecasts.replay build     # writes forecasts/replay_ledger.json
    python -m forecasts.replay score     # writes forecasts/replay_score.json and forecasts/REPLAY.md (one run)
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, "live"), os.path.join(ROOT, "route_test"), os.path.join(ROOT, "eval_v3")):
    if p not in sys.path:
        sys.path.insert(0, p)

AS_OF = dt.date(2025, 11, 30)
END = dt.date(2026, 11, 28)
LAST = dt.date(2029, 12, 31)
LEDGER = os.path.join(HERE, "replay_ledger.json")
SCORE = os.path.join(HERE, "replay_score.json")


def months_before(d: dt.date, m: int) -> dt.date:
    y, mo = divmod(d.month - 1 - m, 12)
    day = min(d.day, [31, 29 if (d.year + y) % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo])
    return dt.date(d.year + y, mo + 1, day)


def build() -> int:
    import calendar
    import hashlib
    from eval_v3 import population as POP
    from eval_v3 import rules as R
    from eval_v3.shopping_list import stems
    notes = {}
    for f in glob.glob(os.path.join(ROOT, "eval_v3", ".cache", "construction_*.json")):
        for n in json.load(open(f)):
            if (n.get("datePublished") or "")[:10] <= AS_OF.isoformat():
                notes[n["id"]] = n
    units_study = json.load(open(os.path.join(ROOT, "eval_v3", "units.json")))
    fit_ids = {r["unit_id"] for r in json.load(open(os.path.join(ROOT, "eval_v3", "st02_window_check.json")))}
    fit_notices = {c["id"] for u in units_study if u["unit_id"] in fit_ids for c in u.get("construction_notices") or []}
    cand, st = [], collections.Counter()
    for n in notes.values():
        title = n.get("titleFi") or ""
        if n.get("mainType") not in ("ContractNotices", "ContractAwardNotices", "PriorInformationNotices", "ContractModificationNotices") or n.get("isPlan"):
            continue
        if not POP.BUILD.search(title.lower()):
            continue
        cpvs = str(n.get("cpvCodes") or "")
        if not any(c.startswith("45") for c in cpvs.split()):
            continue
        nm = n.get("organisationNameFi") or ""
        if POP.CENTRAL.search(nm) or not POP.PUBLIC.search(nm) or not n.get("organisationNationalRegistrationNumber"):
            continue
        n["_main"] = bool(POP.MAJOR.search(title.lower()) or POP.CPV_WHOLE.search(cpvs)) and not POP.TRADE.search(title.lower()) and not POP.EXCL.search(title.lower())
        cand.append(n)
    par = {n["id"]: n["id"] for n in cand}

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    byk, byp = {}, {}
    for n in cand:
        k = (POP.norm_id(n["organisationNationalRegistrationNumber"]), POP.name_key(n["titleFi"])); n["_key"] = k[1]
        if k[1]:
            if k in byk: par[find(n["id"])] = find(byk[k])
            else: byk[k] = n["id"]
        p = n.get("procedureId")
        if p and str(p) != "0":
            if p in byp: par[find(n["id"])] = find(byp[p])
            else: byp[p] = n["id"]
    groups = collections.defaultdict(list)
    for n in cand:
        groups[find(n["id"])].append(n)
    units = []
    for g in groups.values():
        g.sort(key=lambda n: n["datePublished"])
        if any(n["id"] in fit_notices for n in g):
            st["left out: v2 was fitted on it"] += 1; continue
        mains = [n for n in g if n["_main"]]
        if not mains:
            st["no main construction notice"] += 1; continue
        first = mains[0]
        bt = POP.btype(first["titleFi"]) or POP.btype(" ".join(n["titleFi"] for n in g))
        comps = []
        for n in g:
            pub = dt.date.fromisoformat(n["datePublished"][:10])
            if n["id"].startswith("EF-"):
                x = POP.fetch_xml(n["id"])
                if x:
                    tcx = POP.text_completion(re.sub(r"<[^>]+>", " ", x))
                    if tcx:
                        comps.append({"date": tcx[0].isoformat(), "basis": f"stated in eForms notice text ({tcx[1]} precision)", "weak": tcx[1] == "year", "main": n["_main"], "notice": n["id"]})
                    for pp in POP.xml_period(x, pub):
                        comps.append({"date": pp["end"], "basis": "eForms contract period", "weak": bool(pp.get("weak")), "main": n["_main"], "notice": n["id"]})
            tc = POP.text_completion((n.get("titleFi") or "") + ". " + (n.get("descriptionFi") or ""))
            if tc:
                comps.append({"date": tc[0].isoformat(), "basis": f"stated in notice text ({tc[1]} precision)", "weak": tc[1] == "year", "main": n["_main"], "notice": n["id"]})
        if not comps:
            st["no completion date"] += 1; continue
        strong = [c for c in comps if not c["weak"]] or comps
        pick = max(([c for c in strong if c["main"]] or strong), key=lambda c: c["date"])
        cd = dt.date.fromisoformat(pick["date"])
        if not (AS_OF < cd <= LAST):
            st["completion not after the replay date"] += 1; continue
        key = first["_key"] or POP.name_key(first["titleFi"])
        pb = POP.norm_id(first["organisationNationalRegistrationNumber"]); bn = first["organisationNameFi"]
        words = sorted({w for w in re.findall(r"[a-zåäö]{5,}", key) if w not in POP.STOP})
        u = {"unit_id": POP.slug(f"{bn.split()[0]}_{key}")[:60] + "_" + hashlib.sha1((pb + key).encode()).hexdigest()[:4],
             "name": " ".join(w.capitalize() if i == 0 else w for i, w in enumerate(key.split())) or first["titleFi"],
             "aliases": sorted({key} | set(words)) if key else words, "building_type": bt or "unknown",
             "municipality": POP.place(bn) if re.search(r"kaupunki|kunta|kommun|stad", bn, re.I) else "",
             "owner_ids": sorted({POP.norm_id(n["organisationNationalRegistrationNumber"]) for n in g}), "user_ids": [],
             "buyer_names": sorted({n["organisationNameFi"] for n in g}), "primary_buyer_id": pb,
             "construction_notices": [{"id": n["id"], "date": n["datePublished"][:10], "title": n["titleFi"]} for n in g],
             "completion": {"date": pick["date"], "basis": pick["basis"], "notice": pick["notice"]},
             "prediction_date": AS_OF.isoformat(), "source": "hilma_construction_notices"}
        units.append(u)
    units, merged = POP.merge_same_site(units)
    units = POP.attach_users(units)
    rows = []
    for u in units:
        cd = dt.date.fromisoformat(u["completion"]["date"])
        w0, w1 = months_before(cd, 12), cd
        try:
            door = R.predict_v3(dict(u, prediction_date=AS_OF.isoformat()), AS_OF.isoformat(), with_v2=False)["route"]
        except Exception as ex:  # noqa: BLE001
            door = f"ERROR {type(ex).__name__}"
        excl = [w.lower() for w in re.findall(r"[a-zåäöA-ZÅÄÖ]{5,}", " ".join([u.get("municipality") or ""] + u["buyer_names"]))]
        rows.append({"id": "replay_" + u["unit_id"], "unit_id": u["unit_id"], "building": u["name"], "type": u["building_type"],
                     "buyer": u["buyer_names"][0], "buyer_ids": list(dict.fromkeys(u["owner_ids"] + list(u.get("user_ids") or []))),
                     "completion": u["completion"], "window_from": w0.isoformat(), "window_to": w1.isoformat(), "door": door,
                     "tokens": stems([u["name"]] + list(u.get("aliases") or []), excl), "made_as_of": AS_OF.isoformat(),
                     "construction_notices": [c["id"] for c in u["construction_notices"]]})
    json.dump(rows, open(LEDGER, "w"), ensure_ascii=False, indent=1)
    print(f"as of {AS_OF}: notices {len(notes)}, forecasts {len(rows)} (merged {merged}); left out {dict(st)}; doors {dict(collections.Counter(r['door'] for r in rows))}")
    return 0


def score() -> int:
    if os.path.exists(SCORE):
        raise SystemExit("replay_score.json exists: the replay has been scored.")
    from eval_v3 import coverage as C
    from eval_v3 import pipeline as P
    from forecasts.make_forecasts import other_language
    rows = json.load(open(LEDGER))
    test_notices = {r["notice"] for r in json.load(open(os.path.join(ROOT, "eval_v3", "window_v2_test.json"))).get("rows", [])}
    out = []
    for r in rows:
        hit = None
        if r["tokens"]:
            notes = C.own_notices(r["buyer_ids"], END.isoformat(), "furniture") + other_language(r["buyer_ids"], AS_OF, set())
            cand = sorted((n for n in notes if AS_OF.isoformat() < (n.get("datePublished") or "")[:10] <= END.isoformat()
                           and any(t in ((n.get("titleFi") or "") + " " + (n.get("descriptionFi") or "")).lower() for t in r["tokens"])),
                          key=lambda n: n["datePublished"])
            if cand:
                n = cand[0]
                hit = {"notice": n["id"], "date": n["datePublished"][:10], "title": (n.get("titleFi") or "")[:120], "url": P.notice_url(n)}
        opened = r["window_from"] <= END.isoformat()
        if not r["tokens"]:
            v = "unscorable: no name"
        elif hit and hit["notice"] in test_notices:
            v = "in v2's test (not counted)"
        elif hit:
            v = "right" if r["window_from"] <= hit["date"] <= r["window_to"] else "early" if hit["date"] < r["window_from"] else "late"
        elif r["window_to"] > END.isoformat():
            v = "still open"
        elif r["door"] == "FRAMEWORK_CALL_OFF":
            v = "unscorable: club order"
        else:
            v = "miss"
        out.append(dict(r, match=hit, verdict=v, window_opened=opened))
    tally = collections.Counter(x["verdict"] for x in out)
    opened = [x for x in out if x["window_opened"]]
    t_open = collections.Counter(x["verdict"] for x in opened)
    res = {"as_of": AS_OF.isoformat(), "scored_to": END.isoformat(), "rule": "forecasts/replay.py (docstring)",
           "forecasts": len(out), "window_opened": len(opened), "tally_all": dict(tally), "tally_window_opened": dict(t_open), "rows": out}
    json.dump(res, open(SCORE, "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "rows"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit({"build": build, "score": score}[(sys.argv[1:] or ["build"])[0]]())
