#!/usr/bin/env python3
"""Score the Money trace-back: how long before the call was the grant decided? (rule: see sources/traceback_money.py)"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import re
import statistics

from sources.traceback_money import OUT, TRACES, UNITS, accept

GROUP = {"33": "Medical equipment", "38": "Lab equipment", "30": "IT hardware", "48": "Software", "72": "IT services",
         "32": "AV and telecom", "31": "Electrical equipment", "34": "Vehicles", "45": "Construction works",
         "42": "Industrial machinery", "39": "Furniture"}


def date_in_quote(x: dt.date, quote: str) -> bool:
    """Post-hoc stricter check: the quote itself shows the date (year plus day or month number, any common format)."""
    q = quote or ""
    if str(x.year) not in q:
        return False
    return bool(re.search(rf"(?<!\d)0?{x.day}(?!\d)", q) or re.search(rf"(?<!\d)0?{x.month}(?!\d)", q))


def run() -> None:
    units = {u["unit_id"]: u for u in json.load(open(UNITS))["units"]}
    meta = json.load(open(UNITS))["meta"]
    traces = json.load(open(TRACES))
    rows, why = [], collections.Counter()
    for r in traces:
        u = units[r["key"]]
        ok, x, kind = accept(r)
        c = r.get("content") or {}
        if not ok:
            why[kind] += 1
            continue
        call = dt.date.fromisoformat(u["first_call"])
        rows.append({"unit_id": u["unit_id"], "country": u["country"], "buyer": u["buyer"], "division": u["division"],
                     "financing_id": u["financing_id"][:140], "grant_date": x.isoformat(), "date_kind": kind,
                     "call_date": u["first_call"], "lead_days": (call - x).days, "calls": len(u["calls"]),
                     "call_title": u["calls"][0]["title"], "call_ref": u["calls"][0]["notice_ref"], "call_url": u["calls"][0]["url"],
                     "source_type": c.get("source_type"), "source_url": c.get("source_url"), "quote": c.get("quote"),
                     "end_date": c.get("end_date"), "programme": c.get("programme"), "project_title": c.get("project_title"),
                     "date_in_quote": date_in_quote(x, c.get("quote") or "")})
    hc_path = os.path.join(OUT, "money_handcheck.json")
    hc = json.load(open(hc_path))["labels"] if os.path.exists(hc_path) else {}
    for r in rows:
        r["hand_check"] = hc.get(r["unit_id"], "not_checked")
    json.dump(rows, open(os.path.join(OUT, "money_scored.json"), "w"), ensure_ascii=False, indent=1)
    found = sum(1 for r in traces if (r.get("content") or {}).get("found") == "yes")
    leads = sorted(r["lead_days"] for r in rows)
    pos = [d for d in leads if d > 0]
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))] if xs else None
    L = [f"# Money trace-back: the tender names its grant, the grant has a date\n",
         f"Rule fixed before the run (`sources/traceback_money.py`). Dataset: Viran starter set, TED calls for tenders.\n",
         "| Step | Count |", "|---|---|",
         f"| TED calls for tenders in the dataset | {meta['ted_calls']} |",
         f"| ... that say EU funds pay for it | {meta['eu_funded_calls']} |",
         f"| ... and name the grant or project | {meta['calls_naming_a_grant']} |",
         f"| Distinct grants (buyer + identifier) = units | {meta['units']} |",
         f"| Units researched | {len(traces)} |",
         f"| A public record of the grant was reported found | {found} |",
         f"| **Accepted: quote found word for word and a grant date** | **{len(rows)}** |",
         f"| ... of which the quote itself shows the date (stricter, added after the run) | {sum(r['date_in_quote'] for r in rows)} |",
         f"| Not accepted | " + ", ".join(f"{k}: {v}" for k, v in why.most_common()) + " |", ""]
    if rows:
        L += ["## Lead time: grant date to first call for tenders\n",
              f"- Accepted traces: {len(rows)}. Grant came before the call in **{len(pos)} of {len(rows)}**.",
              f"- Lead, all accepted: median **{statistics.median(leads):.0f} days**, middle half {q(leads, .25)} to {q(leads, .75)} days, range {leads[0]} to {leads[-1]}.",
              f"- Date used: decision or signing date in {sum(r['date_kind'] == 'decision' for r in rows)}, project start date in {sum(r['date_kind'] == 'start' for r in rows)}.", ""]
        strict = sorted(r["lead_days"] for r in rows if r["date_in_quote"])
        if strict:
            L += [f"- Stricter subset (date visible in the quote), n = {len(strict)}: median **{statistics.median(strict):.0f} days**, middle half {q(strict, .25)} to {q(strict, .75)}.", ""]
        clean = sorted(r["lead_days"] for r in rows if r["hand_check"] == "ok")
        if clean:
            L += [f"## After the hand check (`money_handcheck.json`)\n",
                  f"- Clean traces (the buyer's own grant, date in the quote, source separate from the tender): **{len(clean)} of {len(rows)}**, "
                  f"in {len({r['country'] for r in rows if r['hand_check'] == 'ok'})} countries.",
                  f"- Lead: median **{statistics.median(clean):.0f} days**, middle half {q(clean, .25)} to {q(clean, .75)}, range {clean[0]} to {clean[-1]}; "
                  f"{sum(d >= 90 for d in clean)} of {len(clean)} at least 90 days, {sum(d >= 180 for d in clean)} at least 180.",
                  "- Set aside: " + ", ".join(f"{k}: {v}" for k, v in collections.Counter(
                      re.sub(r"_of_m\d+", "", r["hand_check"]) for r in rows if r["hand_check"] != "ok").most_common()) + ".", ""]
        L += ["| Where the grant was public | Accepted traces |", "|---|---|"]
        for k, v in collections.Counter(r["source_type"] for r in rows).most_common():
            L.append(f"| {k} | {v} |")
        L += ["", "| Country | Accepted | Median lead (days) |", "|---|---|---|"]
        byc = collections.defaultdict(list)
        for r in rows:
            byc[r["country"]].append(r["lead_days"])
        for k, v in sorted(byc.items(), key=lambda kv: -len(kv[1])):
            L.append(f"| {k} | {len(v)} | {statistics.median(v):.0f} |")
        L += ["", "| Industry | Accepted | Median lead (days) |", "|---|---|---|"]
        byd = collections.defaultdict(list)
        for r in rows:
            byd[GROUP.get(r["division"], "Other")].append(r["lead_days"])
        for k, v in sorted(byd.items(), key=lambda kv: -len(kv[1])):
            L.append(f"| {k} | {len(v)} | {statistics.median(v):.0f} |")
        L += ["", "## Case cards (saw / could have said / happened)\n"]
        seen, n = set(), 0
        for r in sorted([r for r in rows if r["hand_check"] == "ok" and r["lead_days"] > 30], key=lambda r: -r["lead_days"]):
            if r["country"] in seen and n >= 4:
                continue
            seen.add(r["country"]); n += 1
            L += [f"**{r['buyer']} ({r['country']})**: grant `{r['financing_id'][:80]}`",
                  f"- Saw: {r['grant_date']} ({r['date_kind']}), {r['source_type']}: \"{(r['quote'] or '')[:260]}\" [{r['source_url']}]({r['source_url']})",
                  f"- Happened: {r['call_date']}, call for tenders \"{(r['call_title'] or '')[:110]}\" ({r['call_ref']}), **{r['lead_days']} days later**"
                  + (f"; project ends {r['end_date']}" if r["end_date"] and re.match(r"\d{4}", r["end_date"]) else ""), ""]
            if n >= 10:
                break
    open(os.path.join(OUT, "money_traceback.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:40]))


if __name__ == "__main__":
    run()
