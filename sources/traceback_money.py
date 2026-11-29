#!/usr/bin/env python3
"""Trace-back for the Money family: the tender names its grant, the grant has a public date.

EU tender notices (TED eForms) carry two fields the buyer fills in: `eu-fund-lot` ("eu-funds" or not) and
`eu-funds-financing-id-lot` (the grant or project identifier, free text). This script takes every EU-funded call in Viran's
dataset that names its grant, asks one research question per grant ("when was this grant decided, and where is that public?"),
and keeps an answer only if its quote is found word for word in the fetched page.

    python -m sources.traceback_money units    --dataset <dir with notices.parquet>   # build the units (no network)
    python -m sources.traceback_money collect                                          # Parallel Task API + quote check
    python -m sources.traceback_money score                                            # lead times, tables, case cards

Acceptance rule (fixed in git before the first collect run):
  A grant trace COUNTS only if (1) the answer says the record was found, (2) its quote is found word for word in the page
  fetched from its URL, and (3) a grant date parses. The grant date X is the decision / award / agreement date when given,
  otherwise the project start date. Lead time = call publication date - X. Negative or zero leads are kept and reported.
  Everything else is an unverified lead and is counted as "no trace".
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
OUT = os.path.join(HERE, "results")
UNITS = os.path.join(OUT, "money_units.json")
TRACES = os.path.join(OUT, "money_traces.json")

SCHEMA = {"type": "json", "json_schema": {"type": "object", "additionalProperties": False,
          "required": ["found", "project_title", "beneficiary", "programme", "decision_date", "start_date", "end_date",
                       "budget_eur", "date_kind", "quote", "source_url", "source_type"],
          "properties": {
    "found": {"type": "string", "enum": ["yes", "no"], "description": "yes only if a public page names this exact grant or project"},
    "project_title": {"type": "string"},
    "beneficiary": {"type": "string"},
    "programme": {"type": "string", "description": "Fund and programme, e.g. ERDF, RRF, Horizon Europe, Interreg, national name"},
    "decision_date": {"type": "string", "description": "Date the grant was decided, awarded or the grant agreement signed, YYYY-MM-DD (YYYY-MM if only the month is stated), else empty"},
    "start_date": {"type": "string", "description": "Project start date, YYYY-MM-DD or YYYY-MM, else empty"},
    "end_date": {"type": "string", "description": "Project end date or spending deadline, YYYY-MM-DD or YYYY-MM, else empty"},
    "budget_eur": {"type": "string", "description": "Total project budget or grant in euros if stated, else empty"},
    "date_kind": {"type": "string", "enum": ["decision", "agreement_signed", "start", "publication", "none"],
                  "description": "What the quoted date is"},
    "quote": {"type": "string", "description": "One verbatim sentence or table row, in the page's language, that names the project and states the decision or start date (empty if not found)"},
    "source_url": {"type": "string", "description": "URL of the page the quote is from (empty if not found)"},
    "source_type": {"type": "string", "enum": ["eu_funding_register", "national_funding_register", "beneficiary_news", "government_news", "local_news", "procurement_notice", "other", "none"]}}}}


def norm_fid(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip().lower())[:160]


def build_units(dataset: str) -> list[dict]:
    import duckdb
    con = duckdb.connect()
    rows = con.sql(f"""select notice_ref, tender_id::varchar, published_at, country, cpv_codes[1], title, buyer_name, url, raw
                       from '{dataset}/notices.parquet' where source like 'ted%' and notice_type = 'competition'""").fetchall()
    units: dict[tuple, dict] = {}
    n_calls = n_eu = n_fid = 0
    for ref, tid, pub, cc, cpv, title, buyer, url, raw in rows:
        d = json.loads(raw)
        n_calls += 1
        if "eu-funds" not in (d.get("eu-fund-lot") or []):
            continue
        n_eu += 1
        fids = [f for f in dict.fromkeys(d.get("eu-funds-financing-id-lot") or []) if f and len(f.strip()) >= 6]
        if not fids:
            continue
        n_fid += 1
        fid = fids[0]
        key = ((buyer or "").strip().lower(), norm_fid(fid))
        call = {"notice_ref": ref, "published": str(pub)[:10], "title": title, "cpv": cpv, "url": url}
        if key not in units:
            units[key] = {"unit_id": f"m{len(units):03d}", "country": cc, "buyer": buyer, "financing_id": fid,
                          "programme_codes": sorted(set(d.get("eu-funds-programme-lot") or [])), "calls": []}
        units[key]["calls"].append(call)
    out = []
    for u in units.values():
        u["calls"].sort(key=lambda c: c["published"])
        u["first_call"] = u["calls"][0]["published"]
        u["division"] = (u["calls"][0]["cpv"] or "")[:2]
        out.append(u)
    meta = {"ted_calls": n_calls, "eu_funded_calls": n_eu, "calls_naming_a_grant": n_fid, "units": len(out)}
    return out, meta


def question(u: dict) -> str:
    c = u["calls"][0]
    return (f"A public buyer in {u['country']} ({u['buyer']}) published a call for tenders titled \"{c['title']}\". The notice says the "
            f"purchase is paid from an EU-funded project identified as: \"{u['financing_id']}\". Find the official public record of this "
            "grant or project (EU or national funding register such as Kohesio, the EU Funding & Tenders portal, CORDIS, a national "
            "list of operations / beneficiaries, or the beneficiary's or ministry's own announcement). Report when the grant was decided, "
            "awarded or its agreement signed, the project's start and end dates, and quote the sentence or table row that states the date. "
            "Answer found = no unless a page names this exact project or grant identifier.")


def verify_canon(url: str, quote: str) -> tuple[bool, str]:
    """Fetch the page (HTML or PDF) and check the quote word for word, the way verify.py does: both sides through verify._canon."""
    if not url or not quote or not url.startswith("http"):
        return False, "no url or quote"
    try:
        import extract_evidence as ee
        import verify as V
        final, text = ee.fetch(url)
        return V.quote_in(quote, V._canon(text)), f"fetched {final[:120]} ({len(text)} chars)"
    except Exception as e:  # noqa: BLE001 - a page we can't fetch is an unverified lead
        return False, f"fetch failed: {type(e).__name__}: {str(e)[:120]}"


def parse_date(s: str) -> dt.date | None:
    s = (s or "").strip()
    m = re.match(r"^(\d{4})-(\d{2})(?:-(\d{2}))?", s)
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3) or 1))
    except ValueError:
        return None


def accept(r: dict) -> tuple[bool, dt.date | None, str]:
    c = r.get("content") or {}
    if not isinstance(c, dict) or c.get("found") != "yes":
        return False, None, "not found"
    if not r.get("verified"):
        return False, None, "quote not verified"
    x = parse_date(c.get("decision_date")) or parse_date(c.get("start_date"))
    if not x:
        return False, None, "no date"
    return True, x, "decision" if parse_date(c.get("decision_date")) else "start"


def main(argv: list[str]) -> None:
    step = argv[0] if argv else "score"
    os.makedirs(OUT, exist_ok=True)
    if step == "units":
        ds = argv[argv.index("--dataset") + 1]
        units, meta = build_units(ds)
        json.dump({"meta": meta, "units": units}, open(UNITS, "w"), ensure_ascii=False, indent=1)
        print(meta, collections.Counter(u["division"] for u in units).most_common(12))
    elif step == "collect":
        from collect.parallel_task import run_batch
        units = json.load(open(UNITS))["units"]
        if "--limit" in argv:
            units = units[: int(argv[argv.index("--limit") + 1])]
        res = run_batch([{"key": u["unit_id"], "input": question(u)} for u in units], SCHEMA, processor="base", workers=16,
                        verify=False, log=None)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=12) as pool:   # word-for-word check, source and quote both canonicalised (verify._canon)
            for r, (ok, note) in zip(res, pool.map(lambda r: verify_canon((r.get("content") or {}).get("source_url"),
                                                                          (r.get("content") or {}).get("quote")), res)):
                r["verified"], r["verify_note"] = ok, note
        json.dump(res, open(TRACES, "w"), ensure_ascii=False, indent=1)
        print("done", len(res), "verified", sum(bool(r.get("verified")) for r in res))
    elif step == "score":
        import sources.score_money as sm
        sm.run()


if __name__ == "__main__":
    main(sys.argv[1:])
