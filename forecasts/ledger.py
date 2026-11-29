#!/usr/bin/env python3
"""One ledger for every forecast written on 29 Nov 2026, and one scorer that marks each right or wrong as the tenders appear.

    python -m forecasts.ledger build     # writes forecasts/ledger.json from the forecast files below
    python -m forecasts.ledger score     # writes forecasts/ledger_score_<today>.json and prints the tally

Sources (each row keeps a pointer to the file it came from):
  hand cards        forecasts/forecasts_2026-11-29.json (5 Finnish buildings; window v2)
  forward list      forecasts/forward_cards.json (open forecasts) and forecasts/open_windows_2026-11-29.json
  Swedish list      forecasts/forward_se_cards.json (open forecasts), if it exists
  Norwegian list    forecasts/forward_no_cards.json (open forecasts), if it exists (added 29 Nov ~05:30, before Norway's cards existed)
                    For SE and NO, one row per (buyer, source page): TED lists several notices per building (added ~05:50, before any score).
  Finnish grants    sources/fi_grants/bioparts_card.json (3 instruments) and forecasts/money_finland/GRANTS.md (AMPEERI, 3 instruments)
  Croatian schools  sources/croatia_schools/results.json (64 projects; their window comes from 3 projects)

Scoring rule (fixed before the first score; no model in the loop):
  A row's match is the FIRST notice published after the row's made_on date that its match key finds:
    hilma_building  Hilma furniture notices (CPV 39, furniture title filter, plus CPV 39 notices without a Finnish title read from their
                    XML) by the row's buyer IDs whose title or description contains one of the building's name tokens.
    hilma_fulltext  Hilma full-text search for the row's query within notices of the row's buyer IDs (catches English-only notices).
    ted_number      TED notices with a CPV 39 code whose full text contains the project number.
    ted_building    TED notices with a CPV 39 code by a buyer of that name whose procurement title contains the building token.
  Verdict: right if the match is dated inside [window_from, window_to]; early or late if outside; open if no match and the window has
  not ended; after the window: miss, except a row whose door is a club order (FRAMEWORK_CALL_OFF), which is "unscorable from notices"
  (a club order may never be published; read the buyer's decisions by hand). Every match is listed with its URL; a person may reject a
  wrong match in forecasts/ledger_rejections.json ({id: reason}); that never changes the rule.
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
    if p not in sys.path:
        sys.path.insert(0, p)

MADE = "2026-11-29"
LEDGER = os.path.join(HERE, "ledger.json")
TED = "https://api.ted.europa.eu/v3/notices/search"


def _load(path):
    p = os.path.join(ROOT, path)
    return json.load(open(p)) if os.path.exists(p) else None


def build() -> int:
    from eval_v3.shopping_list import stems
    rows = []
    hand = _load("forecasts/forecasts_2026-11-29.json") or []
    from forecasts.make_forecasts import PROJECTS
    tok = {slug: t for slug, _, _, _, t in PROJECTS}
    for c in hand:
        m = re.search(r"completion (\d{4}-\d{2}-\d{2})", c["arithmetic"])
        comp = dt.date.fromisoformat(m.group(1))
        rows.append({"id": "fi_card_" + c["slug"], "family": "change", "country": "FI", "buyer": c["buyer"], "buyer_ids": c["business_ids"],
                     "expects": "loose furniture (CPV 39) for " + c["project"], "window_from": c["window"][0],   # the registry's window
                     "window_to": c["window"][1], "rule": "window v2: the year before opening (locked test 22 of 32)",
                     "source_url": c["trace"]["url"], "quote": c["trace"]["quote"], "door": c["route_frozen_v3"],
                     "match": {"kind": "hilma_building", "ids": c["business_ids"], "tokens": tok.get(c["slug"], [])},
                     "made_in": "forecasts/forecasts_2026-11-29.json", "made_on": MADE})
    units = {u["unit_id"]: u for u in (_load("forecasts/forward_units.json") or []) + (_load("eval_v3/units.json") or [])}
    cards = [r for r in rows if r["id"].startswith("fi_card_")]

    def same_as_a_card(buyer_ids, building, toks):
        """A forward-list building that is also a hand card (same buyer, a card token in its name): keep the card row only."""
        for c in cards:
            if set(buyer_ids) & set(c["buyer_ids"]):
                text = (building + " " + " ".join(toks)).lower()
                if any(t.lower() in text for t in c["match"]["tokens"]) or any(t in c["expects"].lower() for t in toks):
                    return True
        return False
    for path, key in (("forecasts/forward_cards.json", "forward"), ("forecasts/open_windows_2026-11-29.json", "open_windows")):
        for c in _load(path) or []:
            if not str(c.get("status", "")).startswith("open forecast"):
                continue
            u = units.get(c["unit_id"], {})
            excl = [w.lower() for w in re.findall(r"[a-zåäöA-ZÅÄÖ]{5,}", " ".join([u.get("municipality") or ""] + list(u.get("buyer_names") or [])))]
            toks = stems([u.get("name") or c["building"]] + list(u.get("aliases") or []), excl)
            if same_as_a_card(c["business_ids"], c["building"], toks):
                continue   # 4 buildings are both a hand card and a forward-list card (red-team check, 29 Nov): one row each
            rows.append({"id": f"fi_{key}_{c['unit_id']}", "family": "change", "country": "FI", "buyer": c["buyer"], "buyer_ids": c["business_ids"],
                         "expects": "loose furniture (CPV 39) for " + c["building"], "window_from": c["window_v2"][0], "window_to": c["window_v2"][1],
                         "rule": "window v2: the year before opening (locked test 22 of 32)", "source_url": c.get("source_url"),
                         "quote": c.get("quote"), "door": c.get("route_v3"),
                         "match": {"kind": "hilma_building", "ids": c["business_ids"], "tokens": toks}, "made_in": path, "made_on": MADE})
    for path, cc in (("forecasts/forward_se_cards.json", "SE"), ("forecasts/forward_no_cards.json", "NO")):
      seen = set()   # TED lists several notices per building (Norway: 60 cards, about 40 buildings): one row per buyer and source page
      for c in _load(path) or []:
        k = (c["buyer"].lower(), (c.get("source_url") or "").split("?")[0])
        if not c["status"].startswith("open forecast") or k in seen:
            continue
        seen.add(k)
        rows.append({"id": cc.lower() + "_" + c["unit_id"], "family": "change", "country": cc, "buyer": c["buyer"], "buyer_ids": [],
                     "expects": "loose furniture (CPV 39) for " + c["building"], "window_from": c["window_v2"][0], "window_to": c["window_v2"][1],
                     "rule": "window v2, the Finnish rule; untested here", "source_url": c.get("source_url"), "quote": c.get("quote"),
                     "door": "not known", "match": {"kind": "ted_building", "buyer": c["buyer"], "token": c["ted_check"]["token"]},
                     "made_in": path, "made_on": MADE})
    b = _load("sources/fi_grants/bioparts_card.json")
    if b:
        for item, q in (("nano liquid chromatography system", "chromatograph* OR kromatograf* OR nanoLC"),
                        ("vitrification device", "vitrif* OR \"plunge freez*\" OR cryo*"), ("GPU computing cluster", "GPU OR laskentaklust*")):
            rows.append({"id": "fi_grant_bioparts_" + item.split()[0].lower(), "family": "money", "country": "FI", "buyer": b["buyer"],
                         "buyer_ids": [b["business_id"]], "expects": item + " (BioParts, ERDF A81573)", "window_from": MADE,
                         "window_to": b["forecast"]["by"], "rule": "a grant's public equipment list is bought before the project ends (4 of 7 so far)",
                         "source_url": b["equipment_list"]["url"], "quote": b["equipment_list"]["quote"], "door": "OPEN",
                         "match": {"kind": "hilma_fulltext", "ids": [b["business_id"]], "query": f"(BioParts OR A81573) AND ({q})"},
                         "made_in": "sources/fi_grants/bioparts_card.json", "made_on": MADE})
    amp_q = "The project will procure, install and start-up thin film fabrication devices, nanoscale 3D printer and in situ -electron microscope."
    for item, q in (("in situ electron microscope", "elektronimikroskoop* OR \"electron microscope\" OR TEM"),
                    ("nanoscale 3D printer", "\"two-photon\" OR nanoscale OR nanoprint* OR \"3D printer\""),
                    ("thin-film fabrication devices", "\"thin film\" OR ohutkalvo* OR ALD OR sputter* OR \"atomic layer\"")):
        rows.append({"id": "fi_grant_ampeeri_" + item.split()[0].lower(), "family": "money", "country": "FI", "buyer": "Oulun yliopisto",
                     "buyer_ids": ["0245895-5"], "expects": item + " (AMPEERI, Research Council of Finland)", "window_from": MADE,
                     "window_to": "2028-12-31", "rule": "a grant's public equipment list is bought before the roadmap period ends",
                     "source_url": "https://www.oulu.fi/en/news/research-council-finland-grants-funding-for-multidisciplinary-research-infrastructure-centre-for",
                     "quote": amp_q, "door": "OPEN", "match": {"kind": "hilma_fulltext", "ids": ["0245895-5"], "query": q},
                     "made_in": "forecasts/money_finland/GRANTS.md", "made_on": MADE})
    hr = _load("sources/croatia_schools/results.json")
    for f in (hr or {}).get("forecasts", []):
        if f["status"] == "window passed":
            continue
        rows.append({"id": "hr_" + f["project"], "family": "money", "country": "HR", "buyer": f["buyer"], "buyer_ids": [],
                     "expects": "school furniture (CPV 39) printing grant " + f["project"], "window_from": f["window_from"], "window_to": f["window_to"],
                     "rule": "construction call + 440..715 days (window from 3 projects; not powered)", "source_url":
                     f"https://ted.europa.eu/en/notice/-/detail/{f['t0_pub']}", "quote": None, "door": "OPEN",
                     "match": {"kind": "ted_number", "number": f["project"]}, "made_in": "sources/croatia_schools/results.json", "made_on": MADE})
    json.dump(rows, open(LEDGER, "w"), ensure_ascii=False, indent=1)
    import collections
    print(len(rows), dict(collections.Counter((r["country"], r["family"]) for r in rows)))
    return 0


def _ted(query: str, fields: list[str]) -> list[dict]:
    import time
    import urllib.error
    for attempt in range(6):                       # TED answers 429 under load: back off and retry
        req = urllib.request.Request(TED, data=json.dumps({"query": query, "fields": fields, "limit": 100}).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            return json.loads(urllib.request.urlopen(req, timeout=120).read()).get("notices", [])
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 5:
                raise
            time.sleep(2 ** attempt * 3)
    return []


def find(row: dict) -> dict | None:
    m, after = row["match"], row["made_on"]
    if m["kind"] == "hilma_building":
        if not m.get("tokens"):
            return None
        from eval_v3 import coverage as C
        from eval_v3 import pipeline as P
        from forecasts.make_forecasts import other_language
        notes = C.own_notices(m["ids"], dt.date.today().isoformat(), "furniture") + other_language(m["ids"], dt.date.fromisoformat(after), set())
        c = sorted((n for n in notes if (n.get("datePublished") or "")[:10] > after
                    and any(t in ((n.get("titleFi") or "") + " " + (n.get("descriptionFi") or "")).lower() for t in m["tokens"])),
                   key=lambda n: n["datePublished"])
        return {"date": c[0]["datePublished"][:10], "title": (c[0].get("titleFi") or "")[:120], "url": P.notice_url(c[0])} if c else None
    if m["kind"] == "hilma_fulltext":
        import hilma_cache  # noqa: F401
        import buying_route as br
        from eval_v3 import pipeline as P
        out = []
        for bid in m["ids"]:
            out += br.search({"search": m["query"], "queryType": "full", "select": P.SEL, "top": 50, "orderby": "datePublished asc",
                              "filter": f"organisationNationalRegistrationNumber eq '{bid}' and datePublished gt {after}T23:59:59Z"})
        out = sorted((n for n in out if (n.get("datePublished") or "")[:10] > after), key=lambda n: n["datePublished"])
        return {"date": out[0]["datePublished"][:10], "title": (out[0].get("titleFi") or "")[:120], "url": P.notice_url(out[0])} if out else None
    if m["kind"] == "ted_number":
        ns = _ted(f'FT ~ "{m["number"]}" AND classification-cpv IN (39000000) AND publication-date > {after.replace("-", "")}',
                  ["publication-number", "publication-date"])
    elif m["kind"] == "ted_building":
        if not m.get("token"):
            return None
        words = " ".join(re.findall(r"[A-Za-zÅÄÖåäö]{3,}", m["buyer"])[:3])
        ns = [n for n in _ted(f'buyer-name ~ "{words}" AND classification-cpv IN (39000000) AND publication-date > {after.replace("-", "")}',
                              ["publication-number", "publication-date", "title-proc"])
              if m["token"] in (next(iter((n.get("title-proc") or {}).values()), "") or "").lower()]   # any language
    else:
        return None
    ns = sorted(ns, key=lambda n: n["publication-date"])
    return ({"date": ns[0]["publication-date"][:10], "title": "", "url": f"https://ted.europa.eu/en/notice/-/detail/{ns[0]['publication-number']}"}
            if ns else None)


def score() -> int:
    rows = json.load(open(LEDGER))
    rej = _load("forecasts/ledger_rejections.json") or {}
    today = dt.date.today().isoformat()
    out, tally = [], {}
    for r in rows:
        try:
            hit = None if r["id"] in rej else find(r)
            err = None
        except Exception as ex:  # noqa: BLE001
            hit, err = None, f"{type(ex).__name__}: {ex}"[:160]
        if hit:
            v = "right" if r["window_from"] <= hit["date"] <= r["window_to"] else "early" if hit["date"] < r["window_from"] else "late"
        elif err:
            v = "error"
        elif today <= r["window_to"]:
            v = "open" if (r["match"].get("tokens") or r["match"].get("token") or r["match"]["kind"] in ("hilma_fulltext", "ted_number")) else "open (read by hand)"
        else:
            v = "unscorable from notices" if r.get("door") == "FRAMEWORK_CALL_OFF" else "miss"
        tally[v] = tally.get(v, 0) + 1
        out.append({"id": r["id"], "verdict": v, "match": hit, "error": err})
    json.dump({"scored_on": today, "rule": "forecasts/ledger.py (docstring)", "tally": tally, "rows": out},
              open(os.path.join(HERE, f"ledger_score_{today}.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(tally, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit({"build": build, "score": score}[(sys.argv[1:] or ["build"])[0]]())
