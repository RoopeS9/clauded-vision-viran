#!/usr/bin/env python3
"""SUPERSEDED (29 Nov): written for an interim buying_route.py API (check(parties=...)) that the frozen route v2 replaced;
only --offline still works. Use route_test/ for route results.

Re-score the 29 held-out cases with the fixed buying_route.py. EXPLORATORY: defined after the outcomes were seen.

Not pre-registered and not a replacement for score.py / r2/score.py. It reads the frozen score files (made_as_of, anchors,
windows, pre-registered call dates) and the raw case files (buyer, parties, notes), calls Hilma through buying_route.py, and
writes route_rescore.json and route_rescore.md next to this file. Needs HILMA_API_KEY for the collection step.

    python cases/heldout/route_rescore.py            # collect from Hilma (a few minutes) and write json + md
    python cases/heldout/route_rescore.py --offline  # rebuild the md and the tables from the saved json

(a) Route: what buying_route.check() says as of each case's made_as_of (owner + user together) against the route that
    actually happened (period anchor-24 months .. 2026-11-28):
      open call            a call, or the award of a call, that names the building
      DPS/framework call-off  a DPS or framework call-off award that names the building
      nothing visible      neither
    "Names the building" = a keyword of the project (CASE_KEYWORDS below, written by hand from the project name) in the
    notice title or description.
(b) Route-aware outcome, three tiers:
      T0  the pre-registered outcome (a named call or award visible; read from score.json / r2/score.json)
      T1  a purchase that names the building, by the owner or the user: call, award, or DPS/framework call-off award
      T2  T1, or any furniture purchase (call, award or call-off award) by the building's user in the case's window period
          (this can be a different building of the same organisation: it shows the organisation bought, not that it bought this)
    Scored with the case's own pre-registered window (round 1: -14..+3, round 2: -17..-8 vs the anchor) and with the
    refitted Finnish window (-17..-8) for all 29. Light: green_from = max(made_as_of, window_open - 6 months), green until the
    window closes; "in time" = green at least 30 days before the purchase (the rule of light_score.py / verify.triage_light).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
import buying_route as br  # noqa: E402
from score import add_months, wilson  # noqa: E402

TODAY = dt.date(2026, 11, 28)
RUNWAY, LEAD_MIN = 6, 30
d = dt.date.fromisoformat
OUT_JSON = os.path.join(HERE, "route_rescore.json")
OUT_MD = os.path.join(HERE, "route_rescore.md")

# Project keywords (lowercase substrings of title + description). Hand-written from each project's name.
CASE_KEYWORDS = {
    "t1_hamina_neuvotonkoulu": ["neuvotto"], "t1_janakkala_tervakoski": ["tervakosk"], "t1_kouvola_inkeroinen": ["inkeroi"],
    "t1_lempaala_saaksjarvi": ["sääksjärv", "saaksjarv"], "t1_lieto_keskuskoulu": ["taatila", "keskuskoulu"],
    "t1_oulu_tuira": ["tuira", "tuiran"], "t1_pori_itaporin_paivakoti": ["itä-pori", "itäpori", "koivistoinen"],
    "t1_rovaniemi_vaaranlampi": ["vaaranlam"], "t1_tampere_lamminpaa": ["lamminpä"],
    "t1_ylojarvi_valo": ["koulutuskeskus valo", "koulutuskeskuksen valo", "valon laajennus"],
    "t2_astra_abo": ["astra", "tähtikortteli"], "t2_liminga_koulukoti": ["liminga", "limingan koulukod"],
    "t2_loviisa_pelastusasema": ["pelastusasem"], "t2_oulu_saari": ["pääkirjasto"], "t2_oys_f": ["f-rakennu", "oys2030", "oys 2030"],
    "t2_tampere_virastotalo": ["kaupungintalo", "virastotalo"], "t2_turku_paihde": ["päihde", "mäntymäki", "luolavuorentie", "monipalvelukeskus"],
    "t3_kirkkonummi_gesterby": ["gesterby", "winellska"], "t3_kokkola_piispanmaki": ["piispanmä"], "t3_nurmijarvi_lepsama": ["lepsämä", "lintumetsä"],
    "t3_siilinjarvi_ahmo": ["ahmo"], "t3_tuusula_riihikallio": ["riihikallio"], "t3_ylojarvi_kuru": ["kurun "],
    "t4_ahtari_kampus": ["ähtärin kampus", "tuomarniemi"], "t4_karhula_paloasema": ["karhula"], "t4_lappeenranta_paakirjasto": ["pääkirjasto", "parvi"],
    "t4_toholampi_paloasema": ["toholam"], "t4_uusikaupunki_kirjasto": ["pääkirjasto"],
    "t4_vanha_vaasan_sairaala": ["uudisrakennuksen ensikalustus", "vanhan vaasan sairaalan"],
}

# Owner / user organisations that differ from the case's stated buyer, and how each was found (all from the case's own raw
# file; IDs resolved with buying_route.resolve_buyer on the exact Hilma name unless the raw file gives one).
# role: "user" = will use the building (its purchases count for tier T2); "owner" = owns / develops it (tier T1 only).
EXTRA_PARTIES = {
    "t1_tampere_lamminpaa": [dict(name="Tampereen Tilapalvelut Oy", id="2863261-6", role="owner",
                                  found="raw notes: 'Developer is Tampereen Tilapalvelut Oy; the city is the tenant'; ID from t2_tampere_virastotalo other_parties")],
    "t1_ylojarvi_valo": [dict(name="Tredu-Kiinteistöt Oy", name_lookup=True, role="owner", found="raw notes: 'owned by Tredu-Kiinteistöt Oy'; ID by exact Hilma name"),
                         dict(name="Tampereen Tilapalvelut Oy", id="2863261-6", role="owner", found="raw notes: 'developed by Tampereen Tilapalvelut Oy'"),
                         dict(name="Tampereen kaupunki (Tredu)", id="0211675-2", role="user", name_filter="tredu",
                              found="raw notes: Tredu is a tenant; Tredu buys under the City of Tampere's ID, so only notices whose buyer name says Tredu count")],
    "t2_astra_abo": [],   # owner is Åbo Akademin säätiö: raw file says no Hilma buyer ID found; the university (stated buyer) is the user
    "t2_liminga_koulukoti": [dict(name="Senaatti-kiinteistöt", id="1503388-4", role="owner", found="raw other_parties: 'developer'")],
    "t2_tampere_virastotalo": [dict(name="Tampereen Tilapalvelut Oy", id="2863261-6", role="owner", found="raw other_parties: 'developer'")],
    "t2_turku_paihde": [],   # Hemsö (owner/developer): raw file says no buyer ID in Hilma; re-checked, only an unrelated 'c/o Hemsö' company exists
    "t4_ahtari_kampus": [dict(name="Ähtärin kaupunki", name_lookup=True, role="user",
                              found="project name: 'Sedu vocational college + Ähtäri upper secondary school'; the school is the city's; ID by exact Hilma name")],
    "t4_lappeenranta_paakirjasto": [dict(name="Lappeenrannan Toimitilat Oy", name_lookup=True, role="owner",
                                         found="raw notes: 'owner company is Lappeenrannan Toimitilat Oy (architect page)'; ID by exact Hilma name")],
    "t4_vanha_vaasan_sairaala": [dict(name="Vanhan Vaasan sairaala", id="0244688-2", role="user",
                                      found="raw other_parties: 'user of the building; published the furniture award'")],
}
BUYER_ROLE = {"t4_vanha_vaasan_sairaala": "owner"}   # stated buyer Senaatti is the owner here; everyone else's stated buyer is the user
NOT_FOUND_NOTE = {
    "t1_hamina_neuvotonkoulu": "building is leased; the lessor is not named in the case text",
    "t2_astra_abo": "owner Åbo Akademin säätiö has no Hilma buyer ID (raw file)",
    "t2_turku_paihde": "owner Hemsö has no Hilma buyer ID (raw file; re-searched 'Hemsö*' in buyer names: only an unrelated 'c/o Hemsö' housing company)",
    "t3_kirkkonummi_gesterby": "life-cycle contract (YIT) is a supplier, not a buyer",
}


def case_files():
    rows = []
    for rnd, base in ((1, HERE), (2, os.path.join(HERE, "r2"))):
        sc = json.load(open(os.path.join(base, "score.json")))
        for c in sc["cases"]:
            raw = json.load(open(os.path.join(base, "raw", c["id"] + ".json")))
            rows.append((rnd, c, raw))
    return rows


def windows(rnd: int, c: dict):
    if rnd == 1:
        pre = tuple(d(x) for x in c["window_primary"])
    else:
        pre = tuple(d(x) for x in c["window"])
    anc = d(c["anchor"])
    refit = (add_months(anc, -17), add_months(anc, -8))
    return pre, refit


def parties_for(cid: str, raw: dict) -> list[dict]:
    ps = [dict(name=raw["buyer"], id=raw["buyer_business_id"], role=BUYER_ROLE.get(cid, "user"), found="stated buyer of the case (raw file)")]
    for x in EXTRA_PARTIES.get(cid, []):
        x = dict(x)
        if x.get("name_lookup"):
            try:
                x["id"] = br.resolve_buyer(x["name"])
            except SystemExit:
                x["id"] = None
        if x.get("id"):
            ps.append(x)
    return ps


def names_building(rec: dict, kws: list[str]) -> str | None:
    text = ((rec.get("title") or "") + " " + (rec.get("description") or "")).lower()
    for k in kws:
        if k in text:
            return k
    return None


def collect() -> dict:
    br.load_env()
    out = {}
    for rnd, c, raw in case_files():
        cid = c["id"]
        made, anc = d(c["made_as_of"]), d(c["anchor"])
        parties = parties_for(cid, raw)
        ps = [{"name": p["name"], "business_id": p["id"]} for p in parties]
        print(cid, [p["name"] for p in parties], flush=True)
        route = br.check(None, "39", made, parties=ps)
        time.sleep(0.3)
        route_buyer_only = br.check(None, "39", made, parties=ps[:1]) if len(ps) > 1 else None
        time.sleep(0.3)
        start = add_months(anc, -24)
        purchases = []
        for p in parties:
            for rec in br.furniture_purchases([p["id"]], start, TODAY):
                if p.get("name_filter") and p["name_filter"] not in (rec["buyer"] or "").lower():
                    continue
                k = names_building(rec, CASE_KEYWORDS[cid])
                purchases.append({**{k2: v for k2, v in rec.items() if k2 != "description"}, "party": p["name"], "party_role": p["role"],
                                  "names_building": k})
            time.sleep(0.3)
        # the same notice can come up for two parties sharing one ID: keep one
        uniq = {(x["notice"], x["id"]): x for x in purchases}
        slim = lambda r: {k: r[k] for k in ("verdict", "action", "as_of")} | {  # noqa: E731
            "own_frameworks_or_dps": r["own_frameworks_or_dps"], "joint_frameworks_naming_buyer": r["joint_frameworks_naming_buyer"],
            "past_open_calls": r["past_open_calls"], "past_call_offs": r["past_call_offs"], "central_routes_available": r["central_routes_available"][:5]}
        out[cid] = {"round": rnd, "parties": [{k: v for k, v in p.items() if k != "name_lookup"} for p in parties],
                    "party_note": NOT_FOUND_NOTE.get(cid), "route_fixed": slim(route),
                    "route_fixed_primary_buyer_only": slim(route_buyer_only) if route_buyer_only else None,
                    "route_old_saved": (raw.get("buying_route_at_signal_date") or raw.get("buying_route") or {}).get("verdict"),
                    "route_old_saved_basis": "buying_route_at_signal_date" if raw.get("buying_route_at_signal_date") else ("buying_route (as-of date not recorded)" if raw.get("buying_route") else None),
                    "purchases": sorted(uniq.values(), key=lambda x: (x["date"], x["notice"] or ""))}
    return out


# ------------------------------------------------------------------------------------------------------------------------

def actual_route(purchases: list[dict]) -> tuple[str, dict | None]:
    named = [p for p in purchases if p["names_building"]]
    for kind, label in (("call", "open call"), ("award", "open call"), ("call_off_award", "call-off")):
        hit = [p for p in named if p["kind"] == kind]
        if hit:
            return label, hit[0]
    return "nothing visible", None


def predicted(verdict: str) -> str:
    return {"OPEN": "open call", "DPS": "call-off", "FRAMEWORK": "call-off"}.get(verdict, "no call (UNCLEAR)")


def light_in_time(made: dt.date, win: tuple[dt.date, dt.date], day: dt.date) -> str:
    """in_time | late_signal (purchase before the statement) | never_green (window closed before the statement) | too_late"""
    if day < made:
        return "late_signal"
    if win[1] < made:
        return "never_green"
    green_from = max(made, add_months(win[0], -RUNWAY))
    return "in_time" if green_from <= min(win[1], day - dt.timedelta(days=LEAD_MIN)) else "too_late"


def outcome_dates(cid: str, c: dict, purchases: list[dict], win: tuple[dt.date, dt.date]) -> dict:
    """Date of the purchase for each tier (None = nothing visible). Earliest purchase wins."""
    t0 = c.get("call_date") or c.get("award_only_date")
    named = [p for p in purchases if p["names_building"] and p["kind"] in ("call", "award", "call_off_award")]
    t1 = min((p["date"] for p in named), default=None)
    user = [p for p in purchases if p["party_role"] == "user" and p["kind"] in ("call", "award", "call_off_award")
            and win[0].isoformat() <= p["date"] <= win[1].isoformat()]
    t2_b = min((p["date"] for p in user), default=None)
    t2 = min([x for x in (t1, t2_b) if x], default=None)
    return {"T0": t0, "T1": t1, "T2": t2, "T2_user_in_window_only": t2_b}


def analyse(data: dict) -> dict:
    rows = []
    for rnd, c, raw in case_files():
        cid = c["id"]
        x = data[cid]
        made = d(c["made_as_of"])
        pre, refit = windows(rnd, c)
        act, act_p = actual_route(x["purchases"])
        row = {"id": cid, "round": rnd, "project": c["project"], "made_as_of": c["made_as_of"], "anchor": c["anchor"],
               "parties": [f"{p['name']} ({p['role']})" for p in x["parties"]],
               "route_fixed": x["route_fixed"]["verdict"], "route_fixed_primary_only": (x["route_fixed_primary_buyer_only"] or x["route_fixed"])["verdict"],
               "route_old_saved": x["route_old_saved"], "predicted": predicted(x["route_fixed"]["verdict"]),
               "actual": act, "actual_notice": act_p["notice"] if act_p else None,
               "actual_date": act_p["date"] if act_p else None, "actual_title": act_p["title"] if act_p else None,
               "t0_visible": bool(c.get("call_date") or c.get("award_only_date")),
               "pre_window": [y.isoformat() for y in pre], "refit_window": [y.isoformat() for y in refit]}
        for wname, win in (("pre", pre), ("refit", refit)):
            dates = outcome_dates(cid, c, x["purchases"], win)
            row[f"dates_{wname}"] = dates
            for tier in ("T0", "T1", "T2"):
                dd = dates[tier]
                if tier == "T0" and not c.get("call_date"):
                    dd = c.get("call_date")          # pre-registered window/light scoring uses only dated calls
                row[f"{tier}_{wname}_in_window"] = bool(dd and win[0].isoformat() <= dd <= win[1].isoformat())
                row[f"{tier}_{wname}_light"] = light_in_time(made, win, d(dd)) if dd else None
        rows.append(row)
    return {"rows": rows}


def tier_summary(rows: list[dict], wname: str, tier: str, rnd: int | None = None) -> dict:
    rs = [r for r in rows if rnd is None or r["round"] == rnd]
    vis = [r for r in rs if r[f"dates_{wname}"][tier] and (tier != "T0" or True)]
    if tier == "T0":
        vis = [r for r in rs if r["t0_visible"]]
    hits = sum(r[f"{tier}_{wname}_in_window"] for r in rs)
    lights = [r[f"{tier}_{wname}_light"] for r in rs if r[f"{tier}_{wname}_light"]]
    return {"n": len(rs), "visible": len(vis), "in_window": hits, "light_dated": len(lights), "light_in_time": sum(x == "in_time" for x in lights),
            "late_signal": sum(x == "late_signal" for x in lights), "never_green": sum(x == "never_green" for x in lights)}


def confusion(rows: list[dict], key: str) -> dict:
    preds = ["open call", "call-off", "no call (UNCLEAR)"]
    acts = ["open call", "call-off", "nothing visible"]
    tab = {p: {a: 0 for a in acts} for p in preds}
    for r in rows:
        tab[predicted(r[key]) if r[key] else "no call (UNCLEAR)"][r["actual"]] += 1
    return tab


def render(data: dict, an: dict) -> str:
    rows = an["rows"]
    L = ["# Held-out cases re-scored with the fixed `buying_route.py` (exploratory)", "",
         "**Exploratory. Defined after the outcomes were seen. It does not replace the pre-registered numbers** (round 1: 1/17 hit; round 2: "
         "timing 3/4, 3/12 overall; `score.md`, `r2/score.md`). Script `route_rescore.py`, data `route_rescore.json`. "
         f"Hilma queried on {TODAY}; the route is computed as of each case's `made_as_of`.", "",
         "What changed in the tool: several buyers merged (owner + user, each item labelled with its party); only furniture "
         "counts (CPV 391xx or a furniture word in the title; library machines, bus parts, museum showcases, kitchen equipment are dropped); "
         "DPS/framework call-off award notices count as purchases and can set the verdict to DPS/FRAMEWORK.", ""]

    # (a)
    L += ["## (a) Predicted route (as of made_as_of) against the route that happened", "",
          "Actual route = notices that name the building (project keyword in title or description) by the owner or user, "
          "published from 24 months before the anchor to 2026-11-28: **open call** (a call, or the award of one), **call-off** "
          "(a DPS/framework call-off award), else **nothing visible**. Prediction: OPEN = open call; DPS/FRAMEWORK = call-off; UNCLEAR = no call.", ""]
    acts = ["open call", "call-off", "nothing visible"]

    def table(tab):
        t = ["| Predicted \\ Actual | open call | call-off | nothing visible | total |", "|---|---|---|---|---|"]
        for p, v in tab.items():
            t.append(f"| {p} | {v['open call']} | {v['call-off']} | {v['nothing visible']} | {sum(v.values())} |")
        tot = {a: sum(tab[p][a] for p in tab) for a in acts}
        t.append(f"| total | {tot['open call']} | {tot['call-off']} | {tot['nothing visible']} | {sum(tot.values())} |")
        return t

    L += ["**Fixed tool, owner + user, as of made_as_of (n = 29)**", ""] + table(confusion(rows, "route_fixed")) + [""]
    L += ["**Fixed tool, stated buyer only** (isolates the owner + user merge; identical to the line above for cases with one party)", ""] + table(confusion(rows, "route_fixed_primary_only")) + [""]
    old = [dict(r, route_old_saved=r["route_old_saved"]) for r in rows if r["route_old_saved"]]
    L += [f"**Old tool, verdict saved in the raw files** (n = {len(old)}; the 12 round-2 cases of series t4 were never run; round 1 files do not record the as-of date, so this is indicative only)", ""] + table(confusion(old, "route_old_saved")) + [""]

    def agree(key):
        ok = sum((r[key] in ("OPEN",) and r["actual"] == "open call") or (r[key] in ("DPS", "FRAMEWORK") and r["actual"] == "call-off") for r in rows)
        called = sum(r[key] in ("OPEN", "DPS", "FRAMEWORK") for r in rows)
        return ok, called
    for key, lab in (("route_fixed", "fixed, owner + user"), ("route_fixed_primary_only", "fixed, stated buyer only")):
        ok, called = agree(key)
        L.append(f"- {lab}: {ok} of {called} committed verdicts (OPEN/DPS/FRAMEWORK) match the route that happened; "
                 f"{sum(r[key] == 'UNCLEAR' for r in rows)} UNCLEAR.")
    ok, called = sum((r["route_old_saved"] == "OPEN" and r["actual"] == "open call") or (r["route_old_saved"] in ("DPS", "FRAMEWORK") and r["actual"] == "call-off") for r in old), sum(r["route_old_saved"] in ("OPEN", "DPS", "FRAMEWORK") for r in old)
    L += [f"- old tool (saved verdicts): {ok} of {called} committed verdicts match.", ""]

    L += ["### Per case", "", "| Round | Case | Parties used | Old | Fixed | Predicted | Actual (notice, date) |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        a = f"{r['actual']}" + (f" ({r['actual_notice']}, {r['actual_date']})" if r["actual_notice"] else "")
        L.append(f"| {r['round']} | {r['project'][:46]} | {'; '.join(r['parties'])} | {r['route_old_saved'] or '-'} | {r['route_fixed']} | {r['predicted']} | {a} |")
    L.append("")

    # (b)
    T0 = [r for r in rows if r["t0_visible"]]
    inv = [r for r in rows if not r["t0_visible"]]
    t1 = [r for r in inv if r["dates_pre"]["T1"]]
    t2 = [r for r in inv if r["dates_pre"]["T2"]]
    t2only = [r for r in inv if not r["dates_pre"]["T1"] and r["dates_pre"]["T2"]]
    t1_kind = {}
    for r in t1:
        t1_kind[r["actual"]] = t1_kind.get(r["actual"], 0) + 1
    L += ["## (b) A route-aware outcome: how many of the 18 \"no named call\" cases show a purchase?", "",
          "Tiers: **T0** the pre-registered outcome (named call or award visible); **T1** a purchase that names the building "
          "(call, award, or DPS/framework call-off award, by owner or user); **T2** T1, or any furniture purchase by the building's "
          "user in the case's window period (may be another building of the same organisation).", "",
          f"- T0 visible: {len(T0)} of 29; not visible: {len(inv)} (the 18 cases).",
          f"- **T1: {len(t1)} of the {len(inv)} become visible** ({t1_kind}).",
          f"- **T2: {len(t2)} of the {len(inv)} become visible** ({len(t2only)} of them only through the organisation's other purchases in the window).",
          f"- Not visible even at T2: {len(inv) - len(t2)}: " + ", ".join(r["id"] for r in inv if not r["dates_pre"]["T2"]) + ".", ""]
    t1_ids = [r for r in inv if r["dates_pre"]["T1"]]
    if t1_ids:
        L += ["T1 cases (new purchases that name the building):", ""]
        for r in t1_ids:
            tp = [p for p in data[r["id"]]["purchases"] if p["names_building"]][:3]
            L.append(f"- {r['id']}: " + "; ".join(f"{p['date']} {p['kind']} {p['notice']} ({p['party']}) '{p['title'][:70]}' [kw: {p['names_building']}]" for p in tp))
        L.append("")

    # consistency of T1 with T0 on the 11
    miss = [r["id"] for r in T0 if not r["dates_pre"]["T1"]]
    L += [f"Cross-check: the keyword rule finds a named purchase for {len(T0) - len(miss)} of the 11 pre-registered visible cases"
          + (f"; misses: {', '.join(miss)} (the pre-registered match was found by a method this script does not reproduce, e.g. reading the notice text)." if miss else "."), ""]

    def line(wname, tier, label, rnd=None):
        s = tier_summary(rows, wname, tier, rnd)
        return (f"| {label} | {s['visible']}/{s['n']} | {s['in_window']}/{s['n']} | "
                f"{s['light_in_time']}/{s['light_dated']} dated | {s['late_signal']} / {s['never_green']} |")
    for wname, wtitle in (("pre", "Each round's own window (round 1 −14..+3, round 2 −17..−8)"), ("refit", "Refitted Finnish window −17..−8 for all 29 (sensitivity)")):
        L += [f"### Scores on the wider outcome: {wtitle}", "",
              "| Outcome | Visible | Date inside the window | Light green ≥ 30 days before the purchase | Purchase before statement / statement after window |", "|---|---|---|---|---|"]
        for tier, lab in (("T0", "T0 pre-registered (named call dated, or award)"), ("T1", "T1 names the building"), ("T2", "T2 + user's purchases in window")):
            L.append(line(wname, tier, lab))
        L += [""]
        for rnd in (1, 2):
            for tier, lab in (("T0", "T0"), ("T1", "T1"), ("T2", "T2")):
                s = tier_summary(rows, wname, tier, rnd)
                L.append(f"- round {rnd} {lab}: visible {s['visible']}/{s['n']}, in window {s['in_window']}/{s['n']}, light in time {s['light_in_time']}/{s['light_dated']}")
        L.append("")
    L += ["Reading the table: for T0 the window column counts dated calls only (as the pre-registered scorers do: an award alone is not a hit, so "
          "round 1 shows 1/17 and round 2 shows 3 of 12). For T1 and T2 an award or call-off award counts by its publication date, "
          "which is later than the call (the call date of a DPS call-off is not public), so a hit means 'a purchase was published inside the window', "
          "a looser test than 'the call came inside the window'. In T2 the in-window column is high by construction (the user purchase is searched for inside the window). "
          "Light 'in time' for a call-off or award date measures green before the *award*, not before the call.", ""]

    L += ["## How owners and users were found", "",
          "Stated buyer = the buyer in the raw case file. Other parties only where the case's own text names them (raw `other_parties`, `notes`, project name); "
          "business IDs from the raw file or by exact Hilma buyer name (`buying_route.resolve_buyer`).", ""]
    for r in rows:
        ex = [p for p in data[r["id"]]["parties"][1:]]
        note = data[r["id"]]["party_note"]
        if ex or note:
            L.append(f"- **{r['id']}**: " + "; ".join(f"{p['name']} {p['id']} ({p['role']}): {p['found']}" for p in ex) + (f" Not found: {note}." if note else ""))
    L += ["", "Limits: the keyword rule is hand-written and strict (a purchase that never names the project is T2 at best); "
          "buyers sharing one business ID (a city and its units) cannot be told apart in Hilma; "
          "Hilma shows the award of a DPS call-off but not the call, so the call-off date is an upper bound; "
          "the 11 buyer cases of round 2 series t4 have no saved old-tool verdict."]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if "--offline" in argv:
        data = json.load(open(OUT_JSON))["data"]
    else:
        data = collect()
    an = analyse(data)
    json.dump({"generated": TODAY.isoformat(), "exploratory": True, "data": data, "analysis": an,
               "summary": {w: {t: tier_summary(an["rows"], w, t) for t in ("T0", "T1", "T2")} for w in ("pre", "refit")}},
              open(OUT_JSON, "w"), ensure_ascii=False, indent=1)
    md = render(data, an)
    open(OUT_MD, "w").write(md)
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
