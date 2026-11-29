#!/usr/bin/env python3
"""The forward list: every Finnish public building under construction now, with its furniture window and door (automatic).

Pre-registered here, committed before the first run of stages 2 and 3:

Stage 1, population (`python -m forecasts.forward population`): the study's population rules unchanged (eval_v3/population.py: building
  words, main construction notice, public buyer with a business ID, no central purchasing body, completion read from the notice text or
  the eForms contract period), applied to every harvested Hilma construction notice (eval_v3/.cache/construction_*.json, published
  2020-06..2026-11), keeping units whose completion is after today and no later than 2029-12-31. Units already in eval_v3/units.json
  (shared construction notice) are left out. Same-site merge and user IDs as in the study; no hand-added units.
Stage 2, completion (`... verify`): the evidence finder (Parallel Task API, base) asks when each building will be completed or taken
  into use; a date counts only if its quote is found word for word on the fetched page (verify.py rule, both sides normalised), the
  source names the building, and the status is NOT_YET. A unit the finder says is already COMPLETED (verified) is dropped from the list.
  Tier A = verified stated date (used for the window). Tier B = notice date only (listed, no card).
Stage 3, cards (`... cards`): for tier A: window v2 = completion − 12 months .. completion (eval_v3/WINDOW_V2.md); light v2; frozen route
  v3 and club check (eval_v3/rules.py, eval_v3/coverage.py); the named club's own notice (forecasts/club_terms.py); a same-day Hilma
  check (furniture notices by the buyer IDs since completion − 24 months that contain the building's name stem from
  eval_v3/shopping_list.stems; no stem → "name check not possible", never a fallback to the buyer's name).
  Scoring later, as in forecasts/open_windows.py: right if the first furniture purchase naming the building is dated inside v2.

Added after the rule above was committed (29 Nov, ~04:35; reported as its own tier, never merged into tier A's count):
Stage 2b (`... reverify`): answers that failed the plain quote check, name the building and say NOT_YET with a future date are
  re-checked with Hilma's eForms XML (Hilma notice pages) or the rendering fetch (sources/fetch2.py), same word-for-word rule.
  Found -> tier A2. Stage 3 makes cards for A and A2 and labels each card's tier.

Outputs: forecasts/forward_units.json, forecasts/forward_completion.json, forecasts/forward_cards.json, forecasts/FORWARD.md.
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, "live"), os.path.join(ROOT, "route_test"), os.path.join(ROOT, "eval_v3")):
    if p not in sys.path:
        sys.path.insert(0, p)

TODAY = dt.date.today()
LAST = dt.date(2029, 12, 31)
UNITS = os.path.join(HERE, "forward_units.json")
COMP = os.path.join(HERE, "forward_completion.json")
CARDS = os.path.join(HERE, "forward_cards.json")


def population() -> int:
    import calendar
    import hashlib
    from eval_v3 import population as POP
    t0 = time.time()
    notes = {}
    for f in glob.glob(os.path.join(ROOT, "eval_v3", ".cache", "construction_*.json")):
        for n in json.load(open(f)):
            notes[n["id"]] = n
    known = {c["id"] for u in json.load(open(os.path.join(ROOT, "eval_v3", "units.json"))) for c in u.get("construction_notices") or []}
    st, cand = collections.Counter(), []
    for n in notes.values():
        title = n.get("titleFi") or ""
        if n.get("mainType") not in ("ContractNotices", "ContractAwardNotices", "PriorInformationNotices", "ContractModificationNotices") or n.get("isPlan"):
            st["drop_type"] += 1; continue
        if not POP.BUILD.search(title.lower()):
            st["drop_no_building_word"] += 1; continue
        cpvs = str(n.get("cpvCodes") or "")
        if not any(c.startswith("45") for c in cpvs.split()):
            st["drop_cpv"] += 1; continue
        nm = n.get("organisationNameFi") or ""
        if POP.CENTRAL.search(nm):
            st["drop_central_body"] += 1; continue
        if not POP.PUBLIC.search(nm):
            st["drop_not_public_body"] += 1; continue
        if not n.get("organisationNationalRegistrationNumber"):
            st["drop_no_buyer_id"] += 1; continue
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
    units, dropped = [], collections.Counter()
    for g in groups.values():
        g.sort(key=lambda n: n["datePublished"])
        if any(n["id"] in known for n in g):
            dropped["already in the study population"] += 1; continue
        mains = [n for n in g if n["_main"]]
        if not mains:
            dropped["no main construction notice"] += 1; continue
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
                        comps.append({"date": tcx[0].isoformat(), "basis": f"stated in eForms notice text ({tcx[1]} precision)", "notice": n, "quote": tcx[2], "weak": tcx[1] == "year", "main": n["_main"]})
                    for pp in POP.xml_period(x, pub):
                        comps.append({"date": pp["end"], "basis": "eForms contract period: " + pp["field"] + (" (weak)" if pp.get("weak") else ""), "notice": n, "quote": pp["snippet"], "weak": bool(pp.get("weak")), "main": n["_main"]})
            tc = POP.text_completion((n.get("titleFi") or "") + ". " + (n.get("descriptionFi") or ""))
            if tc:
                comps.append({"date": tc[0].isoformat(), "basis": f"stated in notice text ({tc[1]} precision)", "notice": n, "quote": tc[2], "weak": tc[1] == "year", "main": n["_main"]})
        if not comps:
            dropped["no completion date found"] += 1; continue
        strong = [c for c in comps if not c["weak"]] or comps
        pick = max(([c for c in strong if c["main"]] or strong), key=lambda c: c["date"])
        cd = dt.date.fromisoformat(pick["date"])
        if not (TODAY < cd <= LAST):
            dropped["completion not in (today, 2029-12-31]"] += 1; continue
        key = first["_key"] or POP.name_key(first["titleFi"])
        pb = POP.norm_id(first["organisationNationalRegistrationNumber"]); bn = first["organisationNameFi"]
        words = sorted({w for w in re.findall(r"[a-zåäö]{5,}", key) if w not in POP.STOP})
        pd = dt.date(cd.year - 1, cd.month, min(cd.day, calendar.monthrange(cd.year - 1, cd.month)[1]))
        u = {"unit_id": POP.slug(f"{bn.split()[0]}_{key}")[:60] + "_" + hashlib.sha1((pb + key).encode()).hexdigest()[:4],
             "name": " ".join(w.capitalize() if i == 0 else w for i, w in enumerate(key.split())) or first["titleFi"],
             "aliases": sorted({key} | set(words)) if key else words, "building_type": bt or "unknown",
             "municipality": POP.place(bn) if re.search(r"kaupunki|kunta|kommun|stad", bn, re.I) else "",
             "owner_ids": sorted({POP.norm_id(n["organisationNationalRegistrationNumber"]) for n in g}), "user_ids": [],
             "buyer_names": sorted({n["organisationNameFi"] for n in g}), "primary_buyer_id": pb,
             "construction_notices": [{"id": n["id"], "date": n["datePublished"][:10], "title": n["titleFi"], "url": POP.link(n), "type": n["mainType"],
                                       "buyer_id": POP.norm_id(n["organisationNationalRegistrationNumber"]), "role": "main" if n["_main"] else "trade_or_other"} for n in g],
             "completion": {"date": pick["date"], "basis": pick["basis"], "evidence": [{"notice_id": pick["notice"]["id"], "url": POP.link(pick["notice"]), "field_or_quote": pick["quote"]}]},
             "prediction_date": pd.isoformat(), "source": "hilma_construction_notices"}
        units.append(u)
    units, merged = POP.merge_same_site(units)
    units = POP.attach_users(units)
    json.dump(units, open(UNITS, "w"), ensure_ascii=False, indent=1)
    by = collections.Counter(u["building_type"] for u in units)
    print(f"notices {len(notes)}, candidates {len(cand)}, units {len(units)} (merged {merged}); dropped {dict(dropped)}; types {dict(by)}; "
          f"{time.time() - t0:.0f}s")
    return 0


SCHEMA = {"type": "json", "json_schema": {"type": "object", "additionalProperties": False,
          "required": ["status", "opens_on", "names_building", "quote", "source_url"],
          "properties": {
    "status": {"type": "string", "enum": ["COMPLETED", "NOT_YET", "UNKNOWN"],
               "description": "COMPLETED if a source says it is already finished, handed over or in use; NOT_YET if a source says it is not finished yet; else UNKNOWN"},
    "opens_on": {"type": "string", "description": "When it will be (or was) completed, handed over or taken into use: YYYY-MM-DD or YYYY-MM; empty if unknown"},
    "names_building": {"type": "string", "enum": ["yes", "no"]},
    "quote": {"type": "string", "description": "One verbatim sentence from the source stating that date (original language)"},
    "source_url": {"type": "string"}}}}


def question(u: dict) -> str:
    names = ", ".join(dict.fromkeys([u.get("name") or ""] + list(u.get("aliases") or [])))
    return (f"Building: {names} ({(u.get('building_type') or '').replace('_', ' ')}), {u.get('municipality') or ''}, Finland. "
            f"Owner: {', '.join(u.get('buyer_names') or [])}. Construction notices: "
            f"{'; '.join((c.get('title') or '')[:80] for c in (u.get('construction_notices') or [])[:2])}. "
            "Question: when will this building (new building, extension or renovation) be completed, handed over or taken into use? "
            "Use the owner's news and project pages, council decisions, the contractor's news and local news. Give the latest statement.")


def ym(s):
    m = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", s or "")
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3) or 15)) if m else None


def verify() -> int:
    from collect.parallel_task import run_batch
    units = json.load(open(UNITS))
    res = run_batch([{"key": "fwd_" + u["unit_id"], "input": question(u)} for u in units], SCHEMA, processor="base", workers=16,
                    quote_field="quote", url_field="source_url", log=lambda s: None)
    rows = []
    for u, r in zip(units, res):
        c = r.get("content") or {}
        ok = bool(r.get("verified")) and c.get("names_building") == "yes"
        d = ym(c.get("opens_on")) if ok else None
        tier = ("dropped: finished" if ok and c.get("status") == "COMPLETED" else
                "A" if ok and c.get("status") == "NOT_YET" and d and d > TODAY else "B")
        rows.append({"unit_id": u["unit_id"], "notice_date": u["completion"]["date"], "notice_basis": u["completion"]["basis"],
                     "status": c.get("status") if ok else "UNKNOWN", "opens_on": c.get("opens_on") if ok else None,
                     "completion": (d.isoformat() if tier == "A" else u["completion"]["date"]), "tier": tier,
                     "quote": c.get("quote") if ok else None, "source_url": c.get("source_url") if ok else None,
                     "verified": r.get("verified"), "run_id": r.get("run_id")})
    json.dump(rows, open(COMP, "w"), ensure_ascii=False, indent=1)
    print(collections.Counter(r["tier"] for r in rows))
    return 0


def reverify() -> int:
    from eval_v3.reverify_tier2 import check
    comp = json.load(open(COMP))
    units = {u["unit_id"]: u for u in json.load(open(UNITS))}
    from collect.parallel_task import run_batch
    res = run_batch([{"key": "fwd_" + uid, "input": question(units[uid])} for uid in [r["unit_id"] for r in comp]], SCHEMA,
                    processor="base", workers=16, quote_field="quote", url_field="source_url", log=lambda s: None)  # from cache
    n = 0
    for r, x in zip(comp, res):
        c = x.get("content") or {}
        d = ym(c.get("opens_on"))
        if (r["tier"] == "B" and not x.get("verified") and c.get("names_building") == "yes" and c.get("status") == "NOT_YET"
                and d and d > TODAY and c.get("quote") and c.get("source_url")):
            ok, tier, note = check(c["source_url"], c["quote"])
            if ok:
                r.update({"tier": "A2", "completion": d.isoformat(), "status": "NOT_YET", "opens_on": c.get("opens_on"), "quote": c["quote"],
                          "source_url": c["source_url"], "verified_tier": tier})
                n += 1
    json.dump(comp, open(COMP, "w"), ensure_ascii=False, indent=1)
    print("tier A2 added:", n, collections.Counter(r["tier"] for r in comp))
    return 0


def months_before(d: dt.date, m: int) -> dt.date:
    y, mo = divmod(d.month - 1 - m, 12)
    day = min(d.day, [31, 29 if (d.year + y) % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo])
    return dt.date(d.year + y, mo + 1, day)


def cards() -> int:
    from eval_v3 import rules as R
    from eval_v3.shopping_list import stems
    from eval_v3 import coverage as C
    from eval_v3 import pipeline as P
    from forecasts.club_terms import club_terms
    import route_v3
    units = {u["unit_id"]: u for u in json.load(open(UNITS))}
    comp = json.load(open(COMP))
    out = []
    for r in comp:
        if r["tier"] not in ("A", "A2"):
            continue
        u = units[r["unit_id"]]
        cd = dt.date.fromisoformat(r["completion"])
        w0, w1 = months_before(cd, 12), cd
        light = "red" if TODAY > w1 else "green" if TODAY >= months_before(w0, 6) else "yellow"
        card = {"unit_id": u["unit_id"], "building": u["name"], "type": u["building_type"], "buyer": u["buyer_names"][0],
                "business_ids": u["owner_ids"] + u.get("user_ids", []), "completion": r["completion"], "quote": r["quote"], "source_url": r["source_url"],
                "window_v2": [w0.isoformat(), w1.isoformat()], "light_v2": light, "made_on": TODAY.isoformat(), "tier": r["tier"]}
        try:
            p3 = R.predict_v3(dict(u, prediction_date=TODAY.isoformat()), TODAY.isoformat(), with_v2=False)
            cov = route_v3.summarize({"covered": p3["coverage"]["covered"], "systems": [dict(x, evidence_of_use=[{"type": t} for t in x["evidence_of_use"]])
                                                                                     for x in p3["coverage"]["systems"]]})
            cov = route_v3.add_terms(cov, TODAY)
            card.update({"route_v3": p3["route"], "route_v3_why": p3["why"], "coverage": cov.get("summary")})
        except Exception as ex:  # noqa: BLE001
            card.update({"route_v3": "ERROR", "route_v3_why": f"{type(ex).__name__}: {ex}"[:200]})
        excl = [w.lower() for w in re.findall(r"[a-zåäöA-ZÅÄÖ]{5,}", " ".join([u.get("municipality") or ""] + u["buyer_names"]))]
        toks = stems([u["name"]] + list(u.get("aliases") or []), excl)
        if toks:
            notes = C.own_notices(card["business_ids"], TODAY.isoformat(), "furniture")
            since = months_before(cd, 24).isoformat()
            hits = [n for n in notes if (n.get("datePublished") or "")[:10] >= since
                    and any(t in ((n.get("titleFi") or "") + " " + (n.get("descriptionFi") or "")).lower() for t in toks)]
            card["same_day"] = {"tokens": toks, "named_furniture_notices": [{"date": n["datePublished"][:10], "title": (n.get("titleFi") or "")[:100],
                                                                            "url": P.notice_url(n)} for n in hits]}
            card["status"] = "already published" if hits else "open forecast"
        else:
            card["same_day"] = {"tokens": [], "note": "name check not possible (no distinctive name stem)"}
            card["status"] = "open forecast (name check not possible)"
        out.append(card)
        print(f"{u['unit_id'][:44]:44s} {r['completion']} v2 {w0}..{w1} {light:6s} {card.get('route_v3')} {card['status']}", flush=True)
    json.dump(out, open(CARDS, "w"), ensure_ascii=False, indent=1)
    render(out, comp)
    return 0


def render(cards_: list[dict], comp: list[dict]) -> None:
    def f(d):
        return dt.date.fromisoformat(d).strftime("%-d %b %Y")
    tiers = collections.Counter(r["tier"] for r in comp)
    op = [c for c in cards_ if c["status"].startswith("open forecast")]
    lines = ["# The forward list: public buildings under construction in Finland, and when they will buy furniture", "",
             f"Made {f(TODAY.isoformat())} by `python -m forecasts.forward population|verify|cards`, no hand steps; rules in its docstring, "
             "committed before stages 2 and 3 ran.", "",
             f"- Buildings found in Hilma construction notices with completion after today: **{len(comp)}**.",
             f"- Opening date confirmed by a public source (quote found word for word on the fetched page): **{tiers.get('A', 0)}** (tier A, the "
             f"pre-registered rule); found only with Hilma XML or the rendering fetch, added after the rule: {tiers.get('A2', 0)} (tier A2); "
             f"already finished by a source: {tiers.get('dropped: finished', 0)}; notice date only: {tiers.get('B', 0)} (tier B, no card).",
             f"- Of the {len(cards_)} cards (tier A and A2): **{len(op)} open forecasts** ({sum(c.get('tier') == 'A' for c in op)} tier A, from the pre-registered rule; {sum(c.get('tier') == 'A2' for c in op)} tier A2), {sum(c['status'] == 'already published' for c in cards_)} already have a named furniture notice; "
             f"windows open now: {sum(c['window_v2'][0] <= TODAY.isoformat() for c in op)}; opening later: {sum(c['window_v2'][0] > TODAY.isoformat() for c in op)}.",
             f"- Doors (frozen v3): {dict(collections.Counter(c.get('route_v3') for c in op))}.", "",
             "| Building | Type | Buyer | Opens (stated) | Window v2 | Light | Door | Status | Tier | Evidence |", "|---|---|---|---|---|---|---|---|---|---|"]
    for c in sorted(cards_, key=lambda c: c["window_v2"][0]):
        lines.append(f"| {c['building']} | {c['type'].replace('_', ' ')} | {c['buyer']} | {f(c['completion'])} | {f(c['window_v2'][0])} – {f(c['window_v2'][1])} | "
                     f"{c['light_v2']} | {c.get('route_v3')} | {c['status']} | {c.get('tier')} | \"{(c.get('quote') or '')[:120]}\" ([source]({c.get('source_url')})) |")
    open(os.path.join(HERE, "FORWARD.md"), "w").write("\n".join(lines) + "\n")
    print("wrote forecasts/FORWARD.md")


if __name__ == "__main__":
    stage = (sys.argv[1:] or ["population"])[0]
    raise SystemExit({"population": population, "verify": verify, "reverify": reverify, "cards": cards}[stage]())
