#!/usr/bin/env python3
"""The forward list in a third country: Norway, from TED, made from the Swedish template (forecasts/forward_se.py) as PIPELINE.md describes.

Pre-registered here, committed before stages 2 and 3 ran:
Stage 1 (`python -m forecasts.forward_no population`): TED notices with buyer country NOR, a construction CPV (45000000, 452*, 45214*,
  45215*, 45216*, 45453000, 45454000), types cn-standard or can-standard, published 2025-06-01..today. A unit is a notice whose own
  procurement title (title-proc, any language: Norwegian notices on TED are mostly in English) has a building word (BW) and no trade or framework word (EX); notices with the same buyer and the same
  title (lowercased, spaces squeezed) are one unit, keeping the newest notice.
Stage 2 (`... verify`): the evidence finder (Parallel Task API, base) is asked, in English, which building the procurement is for, whether
  it is a new building, extension or renovation of a school, preschool, health or care building, library or rescue station, and when it
  will be completed or taken into use; counted only if its quote is found word for word on the fetched page (verify.py's rule, both sides
  normalised), the source names the building, the status is NOT_YET and the date is after today. Others get no card.
Stage 3 (`... cards`): window v2 = opening − 12 months .. opening (the Finnish rule, eval_v3/WINDOW_V2.md: untested in Sweden), light v2,
  and a same-day TED check: CPV 39 notices since opening − 24 months by a buyer with the same name whose procurement title contains the
  building's name token (the longest title word of 5+ letters that is not a building or works word). Door: not known (the club check is
  built for Finland only). Below-threshold Norwegian calls (Doffin) are not on TED, so "not out yet" covers TED only.
Scoring later: right if the first furniture call naming the building is dated inside its window.
Outputs: forecasts/forward_no_units.json, forward_no_completion.json, forward_no_cards.json, FORWARD_NO.md.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TODAY = dt.date.today()
TED = "https://api.ted.europa.eu/v3/notices/search"
CPV = "45000000 45200000 45210000 45214000 45214100 45214200 45214210 45214220 45214230 45214400 45215000 45215100 45215200 45216000 45216100 45453000 45454000"
BW = re.compile(r"school|skole|kindergarten|barnehage|hospital|sykehus|health cent|helsehus|helsesenter|library|bibliotek|fire station|"
                r"brannstasjon|nursing home|sykehjem|omsorgssenter|care home|care centre|campus|upper secondary|videregående", re.I)
EX = re.compile(r"framework|rammeavtale|maintenance|vedlikehold|ventilation|ventilasjon|electrical|elektro|painting|\broof|\btak\b|facade|fasade|"
                r"window|vindu|demolition|riving|cleaning|renhold|solar|\blift|heis|sprinkler|design|consult|rådgiv|temporary|midlertidig|"
                r"pavilion|modul|lock|alarm|lighting|kitchen|furniture|inventar|inspection|services|equipment|operation|drift", re.I)
WORKS = re.compile(r"^(new|building|school|schools|construction|contract|turnkey|extension|renovation|rehabilitation|phase|stage|total|"
                   r"enterprise|municipality|county|hospital|kindergarten|station|centre|center|nursing|home|health|library|campus|upper|"
                   r"secondary|skole|barnehage|sykehus|nybygg|ombygging|totalentreprise|kommune|fylkeskommune|byggetrinn|rehabilitering|"
                   r"tilbygg|helsehus|sykehjem|omsorgssenter|brannstasjon|bibliotek)$", re.I)
UNITS, COMP, CARDS = (os.path.join(HERE, f) for f in ("forward_no_units.json", "forward_no_completion.json", "forward_no_cards.json"))


def ted(query: str, fields: list[str], page: int = 1, limit: int = 250) -> dict:
    body = {"query": query, "fields": fields, "limit": limit, "page": page}
    req = urllib.request.Request(TED, data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())


def token(title: str) -> str | None:
    ws = [w for w in re.findall(r"[A-Za-zÅÄÖåäöÉé]{5,}", title) if not WORKS.match(w) and not BW.fullmatch(w)]
    return max(ws, key=len).lower() if ws else None


def population() -> int:
    q = (f"buyer-country = NOR AND classification-cpv IN ({CPV}) AND publication-date >= 20250601 AND "
         f"publication-date <= {TODAY:%Y%m%d} AND notice-type IN (cn-standard can-standard)")
    out, page = [], 1
    while True:
        d = ted(q, ["publication-number", "title-proc", "buyer-name", "publication-date", "notice-type"], page)
        out += d["notices"]
        if len(d["notices"]) < 250 or page >= 40:
            break
        page += 1
    units = {}
    for n in out:
        t = next(iter((n.get("title-proc") or {}).values()), "") or ""
        if not BW.search(t) or EX.search(t):
            continue
        buyer = (next(iter((n.get("buyer-name") or {}).values()), None) or [""])[0]
        key = (buyer.lower(), re.sub(r"\s+", " ", t.lower()).strip())
        if key not in units or n["publication-date"] > units[key]["date"]:
            units[key] = {"unit_id": re.sub(r"\W+", "_", f"{buyer}_{t}".lower())[:80], "title": t, "buyer": buyer,
                          "notice": n["publication-number"], "date": n["publication-date"][:10], "type": n.get("notice-type"),
                          "url": f"https://ted.europa.eu/en/notice/-/detail/{n['publication-number']}", "token": token(t)}
    rows = sorted(units.values(), key=lambda u: u["date"])
    json.dump(rows, open(UNITS, "w"), ensure_ascii=False, indent=1)
    print(f"TED notices {len(out)}, building units {len(rows)}")
    return 0


SCHEMA = {"type": "json", "json_schema": {"type": "object", "additionalProperties": False,
          "required": ["building", "kind", "status", "opens_on", "names_building", "quote", "source_url"],
          "properties": {
    "building": {"type": "string", "description": "Name of the building the procurement is for"},
    "kind": {"type": "string", "enum": ["school", "preschool", "health", "care", "library", "rescue", "other"]},
    "status": {"type": "string", "enum": ["COMPLETED", "NOT_YET", "UNKNOWN"],
               "description": "COMPLETED if a source says it is already finished or in use; NOT_YET if not yet; else UNKNOWN"},
    "opens_on": {"type": "string", "description": "When it will be (or was) completed or taken into use: YYYY-MM-DD or YYYY-MM; empty if unknown"},
    "names_building": {"type": "string", "enum": ["yes", "no"]},
    "quote": {"type": "string", "description": "One verbatim sentence from the source stating that date (original language)"},
    "source_url": {"type": "string"}}}}


def question(u: dict) -> str:
    return (f"Norwegian public procurement '{u['title']}' by {u['buyer']} (TED {u['notice']}, published {u['date']}). Which building is it for, "
            "is it a new building, extension or renovation of a school, preschool, health or care building, library or rescue station, and "
            "when will that building be completed or taken into use? Use the buyer's own news and project pages, council decisions, the "
            "contractor's news and local news. Give the latest statement.")


def ym(s):
    m = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", s or "")
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3) or 15)) if m else None


def verify() -> int:
    from collect.parallel_task import run_batch
    units = json.load(open(UNITS))
    res = run_batch([{"key": "no_" + u["unit_id"], "input": question(u)} for u in units], SCHEMA, processor="base", workers=16,
                    quote_field="quote", url_field="source_url", log=lambda s: None)
    rows = []
    for u, r in zip(units, res):
        c = r.get("content") or {}
        d = ym(c.get("opens_on"))
        ok = bool(r.get("verified")) and c.get("names_building") == "yes" and c.get("status") == "NOT_YET" and d and d > TODAY
        rows.append(dict(u, building=c.get("building"), kind=c.get("kind"), status=c.get("status"), opens_on=c.get("opens_on"),
                         quote=c.get("quote"), source_url=c.get("source_url"), verified=r.get("verified"), card=bool(ok),
                         completion=d.isoformat() if ok else None, run_id=r.get("run_id")))
    json.dump(rows, open(COMP, "w"), ensure_ascii=False, indent=1)
    print(collections.Counter((r["card"], r["status"], bool(r["verified"])) for r in rows))
    return 0


def months_before(d: dt.date, m: int) -> dt.date:
    y, mo = divmod(d.month - 1 - m, 12)
    return dt.date(d.year + y, mo + 1, min(d.day, 28))


def cards() -> int:
    rows = [r for r in json.load(open(COMP)) if r["card"]]
    out = []
    for r in rows:
        cd = dt.date.fromisoformat(r["completion"])
        w0, w1 = months_before(cd, 12), cd
        light = "red" if TODAY > w1 else "green" if TODAY >= months_before(w0, 6) else "yellow"
        hits, err = [], None
        if r["token"]:
            words = " ".join(w for w in re.findall(r"[A-Za-zÅÄÖåäö]{3,}", r["buyer"])[:3])
            q = (f'buyer-name ~ "{words}" AND classification-cpv IN (39000000) AND publication-date >= {months_before(cd, 24):%Y%m%d}')
            try:
                d = ted(q, ["publication-number", "title-proc", "publication-date"], 1, 100)
                tt = lambda n: next(iter((n.get("title-proc") or {}).values()), "") or ""
                hits = [{"notice": n["publication-number"], "date": n["publication-date"][:10], "title": tt(n)}
                        for n in d["notices"] if r["token"] in tt(n).lower()]
            except Exception as ex:  # noqa: BLE001
                err = f"{type(ex).__name__}"
        status = ("already published" if hits else "open forecast") if r["token"] else "open forecast (name check not possible)"
        out.append({"unit_id": r["unit_id"], "building": r["building"] or r["title"], "kind": r["kind"], "buyer": r["buyer"], "notice": r["notice"],
                    "completion": r["completion"], "window_v2": [w0.isoformat(), w1.isoformat()], "light_v2": light, "door": "not known",
                    "quote": r["quote"], "source_url": r["source_url"], "ted_check": {"token": r["token"], "hits": hits, "error": err},
                    "status": status, "made_on": TODAY.isoformat()})
    json.dump(out, open(CARDS, "w"), ensure_ascii=False, indent=1)
    comp = json.load(open(COMP))
    op = [c for c in out if c["status"].startswith("open")]
    f = lambda d: dt.date.fromisoformat(d).strftime("%-d %b %Y")
    lines = ["# The forward list, Norway (TED): the Swedish recipe run again", "",
             f"Made {f(TODAY.isoformat())} by `python -m forecasts.forward_no population|verify|cards`; rules in its docstring, committed before "
             "stages 2 and 3 ran. The window rule (the year before opening) was tested in Finland only; the club check is not built for Norway.", "",
             f"- Building units from Norwegian TED construction notices since 1 Jun 2025: **{len(comp)}**; future opening confirmed word for word "
             f"on a public page: **{len(out)}**; open forecasts: **{len(op)}** (windows open now: "
             f"{sum(c['window_v2'][0] <= TODAY.isoformat() for c in op)}, later: {sum(c['window_v2'][0] > TODAY.isoformat() for c in op)}).", "",
             "| Building | Kind | Buyer | Opens (stated) | Window v2 | Light | Status | Evidence |", "|---|---|---|---|---|---|---|---|"]
    for c in sorted(out, key=lambda c: c["window_v2"][0]):
        lines.append(f"| {c['building']} | {c['kind']} | {c['buyer']} | {f(c['completion'])} | {f(c['window_v2'][0])} – {f(c['window_v2'][1])} | "
                     f"{c['light_v2']} | {c['status']} | \"{(c.get('quote') or '')[:120]}\" ([source]({c.get('source_url')})) |")
    open(os.path.join(HERE, "FORWARD_NO.md"), "w").write("\n".join(lines) + "\n")
    print(f"cards {len(out)}, open {len(op)}")
    return 0


if __name__ == "__main__":
    stage = (sys.argv[1:] or ["population"])[0]
    raise SystemExit({"population": population, "verify": verify, "cards": cards}[stage]())
