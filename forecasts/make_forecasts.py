#!/usr/bin/env python3
"""Pitch forecasts: furniture calls that are not published yet, each with its trace, rule, date arithmetic and a same-day check.

    python -m forecasts.make_forecasts            # writes forecasts/forecasts_<today>.json and forecasts/FORECASTS.md

For each project: the completion statement (verbatim quote, checked against the saved snapshot AND re-fetched today), the ST02
window from the registry rule (Finnish furniture: completion − 17 .. − 8 months), the light as of today, the frozen route (v2) and
the coverage line (eval_v3 coverage check), and a same-day search of Hilma (buyer IDs, furniture notices) and TED (buyer name,
CPV 39) for a call that is already out. Commit the output before the pitch: the git timestamp is the proof when the call arrives.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, "live"), os.path.join(ROOT, "route_test")):
    sys.path.insert(0, p)

import verify as V  # noqa: E402
import extract_evidence as ee  # noqa: E402

TODAY = dt.date.today()
def _registry_lag():
    """ST02's Finnish furniture window from the registry (verify.registry_window), and its superseded windows."""
    import yaml
    reg = yaml.safe_load(open(os.path.join(ROOT, "schema", "signal_types.yaml")))
    return V.registry_window(reg["ST02"], -1, "FI", "39"), V.superseded_windows(reg["ST02"], -1, "FI", "39")


LAG, SUPERSEDED = _registry_lag()   # (0, 12) since 29 Nov 2026 (window v2); earlier (8, 17)
RUNWAY = 6             # supplier profile: green from 6 months before the window

PROJECTS = [  # slug, case file (or replay cache), frozen route-v2 file, buyer business ID, building tokens for the same-day check
    ("kokkola_halkokari", "cases/live/kokkola_halkokari.json", "route_v2_kokkola_halkokari", "0179377-8", ["halkokar"]),
    ("pirha_psykiatria", "cases/live/pirha_psykiatria.json", "route_v2_pirha_psykiatria", "3221308-6", ["psykiatri", "lasten- ja nuoriso"]),
    ("pohde_l_talo", "cases/live/pohde_l_talo.json", "route_v2_pohde_oys_l", "3221326-2", ["l-talo", "l-rakennus", "sairaalakoulu"]),
    ("ii_valtari", "cases/live/ii_valtari.json", "route_v2_ii_valtari", "2054621-1", ["valtari"]),
    ("jarvenpaa_mankala", "live/cache/mankala.json", "route_v2_jarvenpaa_mankala", "0126541-4", ["mankala"]),
]
COMPLETION_STAGES = ("expected_completion", "opening", "completion", "handover")


def months_before(d: dt.date, m: int) -> dt.date:
    y, mo = divmod(d.month - 1 - m, 12)
    day = min(d.day, [31, 29 if (d.year + y) % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo])
    return dt.date(d.year + y, mo + 1, day)


def load(slug: str, path: str) -> dict:
    d = json.load(open(os.path.join(ROOT, path)))
    if "meta" in d:  # a replay cache: rebuild the fields a case file has
        r, m = d["result"], d["meta"]
        return {"project": {"name": m["project"]}, "buyer": {"name": m["buyer"]}, "evidence_files": m["evidence_files"],
                "anchor": None, "route": r["buying_route"], "made_as_of": m["made_as_of"]}
    ev = [f"cases/evidence/{e}.json" for e in d.get("evidence_ids", [])]
    return {"project": d["project"], "buyer": d["buyer"], "evidence_files": ev, "anchor": d["prediction"].get("anchor"),
            "route": d.get("buying_route"), "made_as_of": d.get("made_as_of"), "supplier_action": d.get("supplier_action"),
            "user_ids": (d.get("buyer") or {}).get("user_ids") or []}


def quote_checks(ev_files: list[str]) -> list[dict]:
    out = []
    for f in ev_files:
        e = json.load(open(os.path.join(ROOT, f)))
        meta = e["evidence"]
        snap_text = ""
        snap = meta.get("snapshot") or meta.get("snapshot_path")
        if snap and os.path.exists(os.path.join(ROOT, snap)):
            snap_text = V._canon(open(os.path.join(ROOT, snap), encoding="utf-8", errors="replace").read())
        try:
            _, live_text = ee.fetch(meta["url"])
            live_text = V._canon(live_text)
        except Exception as ex:  # noqa: BLE001
            live_text, live_err = "", f"{type(ex).__name__}"
        else:
            live_err = None
        for m in e.get("milestones") or []:
            q = m.get("quote") or ""
            out.append({"evidence": meta["id"], "url": meta["url"], "published_at": meta.get("published_at"), "stage": m.get("stage"),
                        "date": m.get("date"), "quote": q, "in_snapshot": bool(snap_text) and V.quote_in(q, snap_text),
                        "in_page_today": bool(live_text) and V.quote_in(q, live_text), "fetch_error": live_err})
    return out


FURN_ANY = re.compile(r"kalust|huonekalu|möbler|möbel|inredning|furniture|furnishing", re.I)


def other_language(ids: list[str], since: dt.date, seen: set) -> list[dict]:
    """Hilma's index has no Finnish title for notices published only in Swedish or English, so the furniture title filter misses them
    (found by the coach session on the BioParts calls). Read those notices' own titles from the eForms XML, in any language."""
    from eval_v3 import pipeline as P
    out = []
    for bid in ids:
        for n in P.buyer_notices(bid, TODAY.isoformat(), "furniture"):          # the buyer's CPV 39 notices
            if n["id"] in seen or (n.get("titleFi") or "").strip() or (n.get("datePublished") or "")[:10] < since.isoformat():
                continue
            x = P.fetch_notice_xml(n["id"].split("-")[1]) if n["id"].startswith("EF-") else None
            names = re.findall(r"<cac:ProcurementProject>.*?<cbc:Name languageID=\"\w+\">(.*?)</cbc:Name>", x or "", re.S)
            descs = re.findall(r"<cac:ProcurementProject>.*?<cbc:Description languageID=\"\w+\">(.*?)</cbc:Description>", x or "", re.S)
            title = (names or [""])[0]
            if FURN_ANY.search(title) and not re.search(r"ulkokalust|outdoor|utemöbl", title, re.I):
                out.append(dict(n, titleFi=title + " [title from the notice XML]", descriptionFi=" ".join(descs)[:2000]))
                seen.add(n["id"])
    return out


def hilma_check(ids: list[str], since: dt.date, tokens: list[str]) -> dict:
    from eval_v3 import coverage as C
    from eval_v3 import pipeline as P
    notes = C.own_notices(ids, TODAY.isoformat(), "furniture") if ids else []
    notes = notes + other_language(ids, since, {n["id"] for n in notes})
    recent = [n for n in notes if (n.get("datePublished") or "")[:10] >= since.isoformat()]
    hits = [{"date": n["datePublished"][:10], "type": n.get("mainType"), "title": (n.get("titleFi") or "")[:120], "url": P.notice_url(n),
             "names_project": any(t in ((n.get("titleFi") or "") + " " + (n.get("descriptionFi") or "")).lower() for t in tokens)}
            for n in recent]
    return {"query": f"Hilma furniture notices (CPV 39 + furniture filter, plus CPV 39 notices without a Finnish title read from their XML) by business IDs {ids}, published {since}..{TODAY}",
            "n": len(hits), "naming_project": [h for h in hits if h["names_project"]], "hits": hits}


def ted_check(name: str, since: dt.date, tokens: list[str]) -> dict:
    q = f'buyer-name ~ "{name}" AND classification-cpv IN (39000000) AND publication-date >= {since:%Y%m%d}'
    body = {"query": q, "fields": ["publication-number", "publication-date", "notice-title", "notice-type", "buyer-name"], "limit": 50}
    try:
        req = urllib.request.Request("https://api.ted.europa.eu/v3/notices/search", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=40) as r:
            d = json.loads(r.read().decode())
    except Exception as ex:  # noqa: BLE001
        return {"query": q, "error": f"{type(ex).__name__}: {ex}"[:200]}
    hits = []
    for n in d.get("notices") or []:
        title = json.dumps(n.get("notice-title"), ensure_ascii=False)
        bn = n.get("buyer-name") or {}
        buyers = next(iter(bn.values()), []) if isinstance(bn, dict) else bn
        hits.append({"pub": n.get("publication-number"), "date": (n.get("publication-date") or "")[:10], "type": n.get("notice-type"),
                     "title": title[:160], "buyers": buyers[:6],
                     "names_project": any(t in title.lower() for t in tokens)})
    return {"query": q, "n": d.get("totalNoticeCount"), "naming_project": [h for h in hits if h["names_project"]], "hits": hits[:10]}


def main() -> int:
    from eval_v3 import coverage as C
    import route_v3
    cards = []
    from eval_v3 import rules as R
    for slug, path, route_file, bid, tokens in PROJECTS:
        c = load(slug, path)
        qs = quote_checks(c["evidence_files"])
        comp = next((q for q in qs if q["stage"] in COMPLETION_STAGES), None)
        anchor = dt.date.fromisoformat((c["anchor"] or {}).get("date") or comp["date"])
        w0, w1 = months_before(anchor, LAG[1]), months_before(anchor, LAG[0])
        light = "red" if TODAY > w1 else "green" if TODAY >= months_before(w0, RUNWAY) else "yellow"
        ids = [i for i in [bid] + list(c.get("user_ids") or []) if i]
        unit = {"unit_id": slug, "name": c["project"]["name"], "owner_ids": ids, "user_ids": [], "buyer_names": [c["buyer"]["name"]],
                "construction_notices": [], "prediction_date": TODAY.isoformat()}
        route_v2 = json.load(open(os.path.join(ROOT, "cases", "live", "routes", f"{route_file}.json"))).get("verdict")
        try:
            p3 = R.predict_v3(dict(unit, building_type=(c["project"].get("asset_type") or "")), TODAY.isoformat(), with_v2=False)
            route_v3_, why_v3 = p3["route"], p3["why"]
            cov = route_v3.summarize({"covered": p3["coverage"]["covered"], "systems": [dict(x, evidence_of_use=[{"type": t} for t in x["evidence_of_use"]]) for x in p3["coverage"]["systems"]]})
        except Exception as ex:  # noqa: BLE001
            route_v3_, why_v3, cov = "ERROR", f"{type(ex).__name__}: {ex}"[:200], {"summary": "coverage check failed"}
        since = months_before(w0, 12)
        h = hilma_check(ids, since, tokens)
        t = ted_check(c["buyer"]["name"], since, tokens)
        already = bool(h["naming_project"] or (t.get("naming_project") or []))
        cards.append({
            "slug": slug, "project": c["project"]["name"], "buyer": c["buyer"]["name"], "business_ids": ids, "made_on": TODAY.isoformat(),
            "trace": comp, "all_quotes": qs,
            "tender": "Loose furniture (CPV 39) for this building", "supplier": "Furniture supplier (profile sup_demo_furniture_fi)",
            "rule": f"ST02, Finnish furniture: window = completion − {LAG[1]} .. − {LAG[0]} months (registry lag.by_country.FI)",
            "superseded_windows": [[months_before(anchor, hi).isoformat(), months_before(anchor, lo).isoformat(), f"− {hi} .. − {lo} months"]
                                   for lo, hi in SUPERSEDED],
            "arithmetic": f"completion {anchor} − {LAG[1]} months = {w0}; − {LAG[0]} months = {w1}; today {TODAY}: "
                          f"{'inside the window' if w0 <= TODAY <= w1 else ('window opens in ' + str((w0 - TODAY).days) + ' days' if TODAY < w0 else 'window closed')}",
            "window": [w0.isoformat(), w1.isoformat()], "light": light,
            "route_frozen_v2": route_v2, "route_frozen_v3": route_v3_, "route_v3_why": why_v3, "coverage": cov.get("summary"),
            "clubs": cov.get("systems"),
            "same_day_check": {"run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "hilma": h, "ted": t,
                               "already_published": already},
            "supplier_action": c.get("supplier_action")})
        print(f"{slug:20s} window {w0}..{w1} light={light} v2={route_v2} v3={route_v3_} hilma={h['n']} ted={t.get('n')} "
              f"already={already} quote snapshot/live={comp and comp['in_snapshot']}/{comp and comp['in_page_today']}", flush=True)
    out = os.path.join(HERE, f"forecasts_{TODAY}.json")
    json.dump(cards, open(out, "w"), ensure_ascii=False, indent=1)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
