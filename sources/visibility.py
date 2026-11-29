#!/usr/bin/env python3
"""How much of the market can be seen coming? A floor, from a random sample of tenders.

    python -m sources.visibility units   --packets <dir>     # the 120 hand-read tenders and their stated causes (no network)
    python -m sources.visibility collect                     # one research question per stated cause + word-for-word quote check
    python -m sources.visibility score

Sample: the 120 random calls of sources/cause_sample.py (30 per industry: furniture, lab equipment, medical equipment, vehicles;
sampling rule fixed in git before any reading). A tender enters the trace-back if its hand-read label is one of the four
families (money, change, expiry, intent) and its quote was verified.

Question per tender: where and when was this cause first public, before the tender?

Acceptance rule (fixed in git before the first collect run):
  A trace COUNTS only if (1) the answer says a page was found, (2) its quote is found word for word in the page fetched from its
  URL (both sides through verify._canon), (3) a date parses (the page's publication date when given, otherwise the date of the
  event the quote states), and (4) that date is before the tender's publication date.
  Lead = tender publication date - that date. A tender is "seen coming" if its lead is at least 90 days.
  Every accepted trace is then read once by hand (same labels as the Money trace-back): is it this buyer's own cause, is the date
  in the quote, is the source separate from the tender. Only hand-check "ok" rows count in the headline.
Reported per industry as a funnel: sampled -> states a cause in one of the four families -> verified trace -> lead >= 90 days.
The result is a floor: half the tenders state no reason at all, and unverifiable pages are not counted.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
OUT = os.path.join(HERE, "results", "visibility")
FOUR = {"money", "change", "expiry", "intent"}
ASK = {
    "money": "the decision, award or signed agreement of the grant or funding named in the quote",
    "change": "the building, renovation, relocation or new-service project named in the quote: its approval, construction contract, start of works or planned opening",
    "expiry": "the earlier contract or framework agreement that this tender follows or replaces (its award notice, with its end date), or the earlier round of this recurring purchase",
    "intent": "the earlier plan, prior information notice or market consultation for this purchase",
}
SCHEMA = {"type": "json", "json_schema": {"type": "object", "additionalProperties": False,
          "required": ["found", "page_published", "event_date", "event", "quote", "source_url", "source_type"],
          "properties": {
    "found": {"type": "string", "enum": ["yes", "no"], "description": "yes only if a public page, other than this tender's own notice and documents, shows the cause for this buyer"},
    "page_published": {"type": "string", "description": "Date the page or document was published, YYYY-MM-DD (YYYY-MM if only the month is known), else empty"},
    "event_date": {"type": "string", "description": "Date of the event the quote states (decision, award, signing, start), YYYY-MM-DD or YYYY-MM, else empty"},
    "event": {"type": "string", "description": "One short phrase: what happened"},
    "quote": {"type": "string", "description": "One verbatim sentence or table row from the page, in its language, that shows the cause (empty if not found)"},
    "source_url": {"type": "string"},
    "source_type": {"type": "string", "enum": ["eu_funding_register", "national_funding_register", "beneficiary_news", "government_news", "local_news",
                                              "council_minutes", "contractor_news", "procurement_notice", "other", "none"]}}}}


def build_units(packets: str) -> list[dict]:
    from sources.cause_sample import DIVS
    scored = {r["tender_id"]: r for r in json.load(open(os.path.join(HERE, "results", "cause_sample", "scored.json")))}
    units = []
    for div, name in DIVS.items():
        items = json.load(open(os.path.join(packets, f"{div}_{name}.json")))
        labels = {l["tender_id"]: l for l in json.load(open(os.path.join(HERE, "results", "cause_sample", f"{div}_{name}.labels.json")))}
        for it in items:
            sc = scored.get(it["tender_id"], {})
            fams = [f for f in sc.get("counted", []) if f in FOUR]
            title = it["text"].split("\n")[0].replace("TITLE: ", "")[:200]
            units.append({"unit_id": f"v{len(units):03d}", "tender_id": it["tender_id"], "notice_ref": it["notice_ref"], "industry": name,
                          "country": it["country"], "buyer": it["buyer"], "published": it["published"], "url": it["url"], "title": title,
                          "families": fams, "cause": labels.get(it["tender_id"], {}).get("cause", ""), "cause_quote": sc.get("quote", ""),
                          "traceable": bool(fams) and bool(sc.get("quote_verified"))})
    return units


def question(u: dict) -> str:
    fam = u["families"][0]
    return (f"A public buyer in {u['country']} ({u['buyer']}) published a call for tenders on {u['published']} titled \"{u['title']}\". "
            f"Its documents give this reason for the purchase: \"{u['cause_quote']}\" (in short: {u['cause']}). "
            f"Find the earliest public page, published BEFORE {u['published']} and separate from this tender's own notice and documents, that shows "
            f"{ASK[fam]}. Report when that page was published and the date of the event, and quote the sentence or table row that shows it. "
            "Answer found = no unless the page is clearly about this buyer and this cause.")


def parse_date(s: str):
    import re
    m = re.match(r"^(\d{4})-(\d{2})(?:-(\d{2}))?", (s or "").strip())
    if not m:
        return None
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3) or 1))
    except ValueError:
        return None


def accept(r: dict, published: str):
    c = r.get("content") or {}
    if not isinstance(c, dict) or c.get("found") != "yes":
        return False, None, "not found"
    if not r.get("verified"):
        return False, None, "quote not verified"
    x = parse_date(c.get("page_published")) or parse_date(c.get("event_date"))
    if not x:
        return False, None, "no date"
    if x >= dt.date.fromisoformat(published):
        return False, x, "not before the tender"
    return True, x, "page date" if parse_date(c.get("page_published")) else "event date"


def main(argv: list[str]) -> None:
    os.makedirs(OUT, exist_ok=True)
    step = argv[0]
    if step == "units":
        units = build_units(argv[argv.index("--packets") + 1])
        json.dump(units, open(os.path.join(OUT, "units.json"), "w"), ensure_ascii=False, indent=1)
        print(len(units), "traceable", sum(u["traceable"] for u in units), collections.Counter(u["families"][0] for u in units if u["traceable"]))
    elif step == "collect":
        from concurrent.futures import ThreadPoolExecutor
        from collect.parallel_task import run_batch
        from sources.traceback_money import verify_canon
        units = [u for u in json.load(open(os.path.join(OUT, "units.json"))) if u["traceable"]]
        res = run_batch([{"key": u["unit_id"], "input": question(u)} for u in units], SCHEMA, processor="base", workers=16, verify=False, log=None)
        with ThreadPoolExecutor(max_workers=12) as pool:
            for r, (ok, note) in zip(res, pool.map(lambda r: verify_canon((r.get("content") or {}).get("source_url"), (r.get("content") or {}).get("quote")), res)):
                r["verified"], r["verify_note"] = ok, note
        json.dump(res, open(os.path.join(OUT, "traces.json"), "w"), ensure_ascii=False, indent=1)
        print("done", len(res), "verified", sum(bool(r["verified"]) for r in res))
    elif step == "score":
        units = json.load(open(os.path.join(OUT, "units.json")))
        traces = {r["key"]: r for r in json.load(open(os.path.join(OUT, "traces.json")))}
        hc_path = os.path.join(OUT, "handcheck.json")
        hc = json.load(open(hc_path))["labels"] if os.path.exists(hc_path) else None
        rows, why = [], collections.Counter()
        for u in units:
            if not u["traceable"]:
                continue
            r = traces.get(u["unit_id"])
            ok, x, kind = accept(r, u["published"]) if r else (False, None, "not run")
            if not ok:
                why[kind] += 1
                continue
            c = r["content"]
            rows.append({"unit_id": u["unit_id"], "industry": u["industry"], "country": u["country"], "buyer": u["buyer"], "family": u["families"][0],
                         "published": u["published"], "trace_date": x.isoformat(), "date_kind": kind,
                         "lead_days": (dt.date.fromisoformat(u["published"]) - x).days, "title": u["title"], "notice_ref": u["notice_ref"],
                         "cause": u["cause"], "event": c.get("event"), "source_type": c.get("source_type"), "source_url": c.get("source_url"),
                         "quote": c.get("quote"), "hand_check": (hc or {}).get(u["unit_id"], "not_checked")})
        json.dump(rows, open(os.path.join(OUT, "scored.json"), "w"), ensure_ascii=False, indent=1)
        good = [r for r in rows if r["hand_check"] == "ok"] if hc else rows
        L = ["# How much of the market can be seen coming? A floor from 120 random tenders\n",
             "Sampling and acceptance rules fixed in git before the runs (`sources/cause_sample.py`, `sources/visibility.py`). Development numbers: n is small.\n",
             "| Industry | Sampled | States a cause in one of the four families | Verified earlier trace" + (" (hand-checked)" if hc else " (not yet hand-checked)") + " | Seen at least 90 days ahead |", "|---|---|---|---|---|"]
        tot = [0, 0, 0, 0]
        for ind in dict.fromkeys(u["industry"] for u in units):
            n = sum(u["industry"] == ind for u in units)
            t = sum(u["industry"] == ind and u["traceable"] for u in units)
            g = [r for r in good if r["industry"] == ind]
            s = sum(r["lead_days"] >= 90 for r in g)
            tot = [tot[0] + n, tot[1] + t, tot[2] + len(g), tot[3] + s]
            L.append(f"| {ind.replace('_', ' ')} | {n} | {t} | {len(g)} | {s} |")
        L += [f"| **All** | **{tot[0]}** | **{tot[1]}** | **{tot[2]}** | **{tot[3]} ({100 * tot[3] / tot[0]:.0f}%)** |", ""]
        if good:
            leads = sorted(r["lead_days"] for r in good)
            L += [f"- Lead of the verified traces (n = {len(leads)}): median {statistics.median(leads):.0f} days, range {leads[0]} to {leads[-1]}.",
                  "- By family: " + ", ".join(f"{k}: {v}" for k, v in collections.Counter(r["family"] for r in good).most_common()) + ".",
                  "- Where the trace was public: " + ", ".join(f"{k}: {v}" for k, v in collections.Counter(r["source_type"] for r in good).most_common()) + ".",
                  f"- Date used: the page's own publication date in {sum(r['date_kind'] == 'page date' for r in good)}, the event date in {sum(r['date_kind'] == 'event date' for r in good)}."]
        L += ["- Not accepted by the rule: " + ", ".join(f"{k}: {v}" for k, v in why.most_common()) + "."]
        if hc:
            L += ["- Set aside in the hand check: " + (", ".join(f"{k}: {v}" for k, v in collections.Counter(r["hand_check"] for r in rows if r["hand_check"] != "ok").most_common()) or "none") + "."]
        L += ["", "## The verified traces\n"]
        for r in sorted(good, key=lambda r: -r["lead_days"]):
            L += [f"- **{r['buyer'][:70]} ({r['country']}, {r['industry'].replace('_', ' ')}, {r['family']})**: {r['trace_date']} {r['event'] or ''} → call {r['published']} "
                  f"\"{r['title'][:80]}\" ({r['notice_ref']}), **{r['lead_days']} days**. \"{(r['quote'] or '')[:200]}\" [{r['source_type']}]({r['source_url']})"]
        open(os.path.join(OUT, "RESULTS.md"), "w").write("\n".join(L) + "\n")
        print("\n".join(L[:16]))


if __name__ == "__main__":
    main(sys.argv[1:])
