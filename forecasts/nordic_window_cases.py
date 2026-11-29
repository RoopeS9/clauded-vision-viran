#!/usr/bin/env python3
"""Worked cases (development), hand-read; NOT a test of the rule: when did Swedish and Norwegian furniture calls come, relative to
the building's opening? (Window v2 = the year before opening was tested only in Finland; the Swedish and Norwegian forward lists use it.)

Fixed here before the finder ran:
  Units: TED calls for tenders (cn-standard) by buyers in Sweden or Norway, 2024-01-01..today, with a furniture CPV (391*, 3911*, 3912*,
    3913*, 3915*, 3916*) whose procurement title names ONE specific building and has a furniture word; frameworks, DPSs and titles for
    many sites are left out. One unit per building: its earliest call. The list (BUILDINGS below) was read from the TED titles by hand.
  Opening date: the evidence finder (Parallel Task API, base) is asked when the building was or will be completed or taken into use;
    counted only if its quote is found word for word on the fetched page (verify.py's rule) and the source names the building.
  Report: months from the first call to the opening; inside the year before opening (0..12 months), earlier (> 12), later (< 0).
    Every case is read by hand before it is reported.

    python -m forecasts.nordic_window_cases
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

BUILDINGS = [  # country, buyer, building as the call names it, first call date, TED publication number, call title
    ("SE", "Umeå kommun", "Carlsundsskolan", "2024-01-19", "40219-2024", "Inventarier till Carlsundsskolan"),
    ("SE", "Bodens kommun", "Kyrkkläppens förskola", "2024-02-27", "120273-2024", "Möbler och inredning till Kyrkkläppens förskola"),
    ("SE", "Högskolan Dalarna", "Campus Borlänge", "2024-02-28", "121549-2024", "Möbler till campus Borlänge"),
    ("SE", "Vellinge kommun", "Henriksdalskolan", "2024-09-26", "580168-2024", "Möbler och inredning till Henriksdalskolan"),
    ("SE", "Vellinge kommun", "Tångvalla förskola", "2025-04-29", "275603-2025", "Upphandling av möbler till Tångvalla förskola"),
    ("SE", "Kungliga Tekniska högskolan", "KTH:s bibliotek", "2025-12-23", "858513-2025", "Möbler och inredning till KTH:s bibliotek"),
    ("SE", "Skurups kommun", "Västerängskolan i Skurup", "2026-01-12", "18130-2026", "Möbler och inredning till Västerängskolan i Skurup"),
    ("SE", "Vellinge kommun", "Tångvallaskolan", "2026-01-26", "57054-2026", "Möbler Tångvallaskolan"),
    ("SE", "Sigtuna kommun", "Kulturhuset Mimer", "2026-02-17", "112937-2026", "Kulturhuset Mimer Lös inredning"),
    ("SE", "Burlövs kommun", "Kronetorpsskolan", "2026-03-18", "188696-2026", "Upphandling av möbler och inredning till Kronetorpsskolan"),
    ("SE", "Huddinge kommun", "Huddinge nytt kommunhus och huvudbibliotek", "2026-05-06", "310301-2026", "Återbrukade möbler och rekonditionering för nytt kommunhus och huvudbibliotek"),
    ("NO", "Halden kommune", "Os skole (Halden)", "2024-02-14", "94683-2024", "New furniture and fixtures for Os School"),
    ("NO", "Hammerfest kommune", "Hammerfest helsesenter (new health centre)", "2024-06-19", "362319-2024", "Furniture for the new Hammerfest health centre"),
    ("NO", "Haugesund kommune", "Haraldsvang skole (ungdomsskole og flerbrukshall)", "2024-08-23", "507074-2024", "New furniture for Haraldsvang secondary school and multi-purpose hall"),
    ("NO", "Aurskog-Høland kommune", "Aursmoen barnehage og skole", "2024-08-26", "510495-2024", "Furniture for the new Aursmoen nursery and school"),
    ("NO", "Åsnes kommune", "Flisa barneskole", "2024-11-05", "672585-2024", "Furniture for the new Flisa primary school."),
    ("NO", "Sykehusbygg HF", "Nye Stavanger universitetssjukehus (Ullandhaug)", "2024-12-24", "793447-2024", "New Stavanger University Hospital - IO-9202 Furniture 2"),
    ("NO", "Hitra kommune", "Nye Fillan skole", "2025-04-09", "228387-2025", "Procurement of mobile fixtures and furniture for the New Fillan School"),
    ("NO", "Lindesnes kommune", "Lindesnes omsorgssenter og helsesenter (new sheltered accommodation and health centre)", "2025-04-10", "234610-2025", "Furniture for a new sheltered accommodation centre and health centre."),
    ("NO", "Harstad kommune", "Harstad helsesenter (new health centre)", "2025-04-15", "244700-2025", "Office furniture and furniture for common areas for the new Health Centre Harstad."),
    ("NO", "Sykehusinnkjøp HF", "Ny sikkerhetspsykiatri på Ila (NSP)", "2025-04-30", "279312-2025", "Furniture for New Security Psychiatry at Ila (NSP)"),
    ("NO", "Arendal kommune", "Campus KRS / Vitensenter (Arendal)", "2025-06-19", "395870-2025", "Furniture and fixed fixtures for the Science Centre Campus KRS"),
    ("NO", "HRP AS (Senja kommune)", "Finnsnes barneskole og flerbrukshall", "2025-07-07", "437487-2025", "School furniture and fixtures - New Finnsnes primary school and multi-purpose hall"),
    ("NO", "Tromsø kommune", "Kvaløysletta ungdomsskole", "2025-11-03", "726576-2025", "Furniture and fixtures for the new Kvaløysletta secondary school"),
    ("NO", "Jevnaker kommune", "Jevnaker ungdomsskole", "2026-04-21", "269732-2026", "Furniture and fixtures for the new Jevnaker secondary school"),
]
OUT = os.path.join(HERE, "nordic_window_cases.json")
SCHEMA = {"type": "json", "json_schema": {"type": "object", "additionalProperties": False,
          "required": ["status", "opened_on", "names_building", "quote", "source_url"],
          "properties": {
    "status": {"type": "string", "enum": ["COMPLETED", "NOT_YET", "UNKNOWN"]},
    "opened_on": {"type": "string", "description": "When the building was (or will be) completed, handed over or taken into use: YYYY-MM-DD or YYYY-MM; empty if unknown"},
    "names_building": {"type": "string", "enum": ["yes", "no"]},
    "quote": {"type": "string", "description": "One verbatim sentence from the source stating that date (original language)"},
    "source_url": {"type": "string"}}}}


def ym(s):
    m = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", s or "")
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3) or 15)) if m else None


def main() -> int:
    from collect.parallel_task import run_batch
    items = [{"key": f"nordic_{pub}", "input": (f"Building: {b} ({'Sweden' if c == 'SE' else 'Norway'}), owner {buyer}. A furniture call for it was "
              f"published on {d} (TED {pub}: '{t}'). Question: when was or will this building be completed, handed over or taken into use? "
              "Use the owner's news and project pages, council decisions, the contractor's news and local news.")}
             for c, buyer, b, d, pub, t in BUILDINGS]
    res = run_batch(items, SCHEMA, processor="base", workers=16, log=lambda s: None)
    rows = []
    for (c, buyer, b, d, pub, t), r in zip(BUILDINGS, res):
        x = r.get("content") or {}
        op = ym(x.get("opened_on")) if (r.get("verified") and x.get("names_building") == "yes" and x.get("status") in ("COMPLETED", "NOT_YET")) else None
        mb = (op - dt.date.fromisoformat(d)).days / 30.44 if op else None   # unrounded, as in the Finnish locked test
        rows.append({"country": c, "buyer": buyer, "building": b, "first_call": d, "ted": pub, "call_title": t, "opened_on": x.get("opened_on"),
                     "status": x.get("status"), "quote": x.get("quote"), "source_url": x.get("source_url"), "verified": r.get("verified"),
                     "counted": op is not None, "months_before_opening": None if mb is None else round(mb, 2),
                     "where": None if mb is None else "inside the year before" if 0 <= mb <= 12 else "earlier" if mb > 12 else "after opening"})
    json.dump(rows, open(OUT, "w"), ensure_ascii=False, indent=1)
    from collections import Counter
    print(Counter(r["where"] for r in rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
