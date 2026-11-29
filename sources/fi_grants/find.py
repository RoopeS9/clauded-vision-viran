#!/usr/bin/env python3
"""Money family, Finland, lab and research equipment: find grant-funded equipment purchases that have not been tendered yet.

    python -m sources.fi_grants.find collect     # one research question per region (Parallel Task API), quotes checked word for word
    python -m sources.fi_grants.find list

A candidate COUNTS only if its quote is found word for word on its page (tier 1 or 2, sources/fetch2.py) and the quote or page
names the equipment or the investment. Whether a call is already out is checked separately (Hilma and TED), not here.
Forecast rule: grant decided on X -> first call within X + 188 .. X + 641 days (middle half of 23 clean grant traces,
sources/results/money_traceback.md), and never after the project's end date.
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
REGIONS = ["Pirkanmaa (Tampere)", "Pohjois-Pohjanmaa (Oulu)", "Pohjois-Savo (Kuopio)", "Varsinais-Suomi (Turku)", "Uusimaa (Helsinki, Espoo)",
           "Keski-Suomi (Jyväskylä)", "Etelä-Karjala (Lappeenranta)", "Lappi (Rovaniemi)", "Pohjois-Karjala (Joensuu)", "Satakunta and Etelä-Pohjanmaa (Pori, Seinäjoki)",
           "Kymenlaakso and Päijät-Häme (Kotka, Lahti)", "Kainuu and Keski-Pohjanmaa (Kajaani, Kokkola)"]
ITEM = {"type": "object", "additionalProperties": False,
        "required": ["beneficiary", "project_name", "project_code", "fund", "decision_date", "start_date", "end_date", "budget_eur", "equipment", "quote", "source_url"],
        "properties": {
            "beneficiary": {"type": "string", "description": "The university, university of applied sciences, research institute or hospital that will buy the equipment"},
            "project_name": {"type": "string"},
            "project_code": {"type": "string", "description": "Project code (e.g. EURA 2021 code A8xxxx, or the funder's decision number), else empty"},
            "fund": {"type": "string", "description": "ERDF (EAKR), JTF, Research Council of Finland FIRI, Business Finland, or other"},
            "decision_date": {"type": "string", "description": "Date the funding was decided or announced, YYYY-MM-DD or YYYY-MM, else empty"},
            "start_date": {"type": "string", "description": "Project start date, YYYY-MM-DD or YYYY-MM, else empty"},
            "end_date": {"type": "string", "description": "Project end date, YYYY-MM-DD or YYYY-MM, else empty"},
            "budget_eur": {"type": "string"},
            "equipment": {"type": "string", "description": "The instruments or laboratory equipment the project will buy, as the page describes them"},
            "quote": {"type": "string", "description": "One verbatim sentence from the page, in Finnish or as written, that says the project buys or invests in equipment (name the equipment if the page does)"},
            "source_url": {"type": "string"}}}
SCHEMA = {"type": "json", "json_schema": {"type": "object", "additionalProperties": False, "required": ["projects"],
          "properties": {"projects": {"type": "array", "items": ITEM, "description": "Up to 8 projects; fewer if fewer are found"}}}}


def question(region: str) -> str:
    return (f"Region of Finland: {region}. Find publicly funded INVESTMENT projects, decided or started between January 2025 and November 2026 and still "
            "running, in which a university, university of applied sciences, research institute or hospital will BUY laboratory, research or measurement "
            "equipment (for example a mass spectrometer, microscope, test rig, 3D printer for metal, sequencer, measurement system). Typical sources: the "
            "EURA 2021 project register (eura2021.fi, EAKR/JTF 'investointihanke'), regional council funding decisions, the Research Council of Finland's "
            "FIRI research-infrastructure decisions, and the beneficiary's own news. For each project give the beneficiary, project name and code, the "
            "fund, decision, start and end dates, the budget, the equipment to be bought, and one verbatim sentence that says equipment will be bought. "
            "Only include projects where a page states the equipment purchase; do not include projects that only fund staff or studies.")


def collect() -> None:
    from collect.parallel_task import run_one
    from sources.fetch2 import check_quote
    with ThreadPoolExecutor(max_workers=12) as pool:
        res = list(pool.map(lambda r: run_one(question(r), SCHEMA, "core"), REGIONS))
    items = []
    for region, r in zip(REGIONS, res):
        for p in ((r.get("content") or {}).get("projects") or []):
            items.append(dict(p, region=region))
        print(region, len((r.get("content") or {}).get("projects") or []), r.get("error") or "", r.get("seconds"), flush=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for it, (ok, tier, note) in zip(items, pool.map(lambda it: check_quote(it.get("source_url"), it.get("quote")), items)):
            it["verified"], it["verified_tier"], it["verify_note"] = ok, tier, note
    json.dump(items, open(os.path.join(HERE, "candidates.json"), "w"), ensure_ascii=False, indent=1)
    print("candidates", len(items), "verified", sum(i["verified"] for i in items))


def show() -> None:
    for i, it in enumerate(json.load(open(os.path.join(HERE, "candidates.json")))):
        if it["verified"]:
            print(f"{i:02d} {it['beneficiary'][:38]} | {it['project_code'][:10]} | {it['fund'][:14]} | dec {it['decision_date']} start {it['start_date']} end {it['end_date']} | {it['budget_eur'][:14]}\n"
                  f"    equip: {it['equipment'][:120]}\n    q: {it['quote'][:200]}\n    {it['source_url'][:110]}")


if __name__ == "__main__":
    {"collect": collect, "list": show}[sys.argv[1]]()
