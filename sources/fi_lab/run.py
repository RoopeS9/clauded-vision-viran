#!/usr/bin/env python3
"""Finnish lab-equipment calls on TED, 2025-01-01 .. 2026-11-28: how many are grant-funded, and was the grant public before the call?

    python -m sources.fi_lab.run units | collect | score

Population: every Finnish call for tenders on TED with main product code 38* in the period (263 calls; fetched once, ted_calls.json).
Money mark: the EU-funds field says yes, OR the notice text states a funder or a funded project (regex, then each sentence read by
hand; conditional phrases such as "if funding is arranged" and leasing clauses are dropped: `drop` below).
Trace-back and acceptance rule: identical to sources/visibility.py (rule committed in 1cafa6e): page found, quote word for word
(tier 1 or 2), page dated before the call, then a hand check. "Seen coming" = at least 90 days.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
DROP = ("mikäli rahoitus", "leasing", "rahoitusmuodoksi", "ennakoitu rahoitus", "rahoitus sitä varten")


def units() -> list[dict]:
    calls = json.load(open(os.path.join(HERE, "ted_calls.json")))
    out = []
    for c in calls:
        s = c.get("funding_sentence") or ""
        if any(d in s.lower() for d in DROP):
            s = ""
        if not (c["eu"] or s):
            continue
        out.append({"unit_id": "f" + c["pub"], "pub": c["pub"], "published": c["date"], "buyer": c["buyer"], "title": c["title"],
                    "eu_flag": c["eu"], "funding_sentence": s, "fid": c.get("fid")})
    json.dump({"population": len(calls), "units": out}, open(os.path.join(HERE, "units.json"), "w"), ensure_ascii=False, indent=1)
    print("population", len(calls), "with a Money mark", len(out), "| EU flag", sum(u["eu_flag"] for u in out), "| sentence", sum(bool(u["funding_sentence"]) for u in out))
    return out


def question(u: dict) -> str:
    why = u["funding_sentence"] or f"the notice says EU funds pay for it (identifier: {u['fid']})"
    return (f"A Finnish public buyer ({u['buyer']}) published a call for tenders on {u['published']} titled \"{u['title']}\". About its funding the notice says: "
            f"\"{why}\". Find the earliest public page, published BEFORE {u['published']} and separate from this tender's own notice and documents, that shows the "
            "grant or funded project behind this purchase: the funding decision, the project's own page, or news of the grant. Report when that page was published "
            "and the date of the event, and quote the sentence or table row that shows it. Answer found = no unless the page is clearly about this buyer and this "
            "funding or project.")


def collect() -> None:
    from concurrent.futures import ThreadPoolExecutor
    from collect.parallel_task import run_batch
    from sources.fetch2 import check_quote
    from sources.visibility import SCHEMA
    us = json.load(open(os.path.join(HERE, "units.json")))["units"]
    res = run_batch([{"key": u["unit_id"], "input": question(u)} for u in us], SCHEMA, processor="base", workers=16, verify=False, log=None)
    with ThreadPoolExecutor(max_workers=8) as pool:
        for r, (ok, tier, note) in zip(res, pool.map(lambda r: check_quote((r.get("content") or {}).get("source_url"), (r.get("content") or {}).get("quote")), res)):
            r["verified"], r["verified_tier"], r["verify_note"] = ok, tier, note
    json.dump(res, open(os.path.join(HERE, "traces.json"), "w"), ensure_ascii=False, indent=1)
    print("done", len(res), "verified", sum(bool(r["verified"]) for r in res))


def score() -> None:
    from sources.visibility import accept
    d = json.load(open(os.path.join(HERE, "units.json")))
    us, pop = d["units"], d["population"]
    traces = {r["key"]: r for r in json.load(open(os.path.join(HERE, "traces.json")))}
    hp = os.path.join(HERE, "handcheck.json")
    hc = json.load(open(hp))["labels"] if os.path.exists(hp) else None
    rows, why = [], collections.Counter()
    for u in us:
        r = traces.get(u["unit_id"])
        ok, x, kind = accept(r, u["published"]) if r else (False, None, "not run")
        if not ok:
            why[kind] += 1
            continue
        c = r["content"]
        rows.append({"unit_id": u["unit_id"], "buyer": u["buyer"], "title": u["title"], "published": u["published"], "trace_date": x.isoformat(),
                     "lead_days": (dt.date.fromisoformat(u["published"]) - x).days, "event": c.get("event"), "source_type": c.get("source_type"),
                     "source_url": c.get("source_url"), "quote": c.get("quote"), "funding_sentence": u["funding_sentence"],
                     "hand_check": (hc or {}).get(u["unit_id"], "not_checked")})
    json.dump(rows, open(os.path.join(HERE, "scored.json"), "w"), ensure_ascii=False, indent=1)
    good = [r for r in rows if r["hand_check"] == "ok"] if hc else rows
    seen = [r for r in good if r["lead_days"] >= 90]
    leads = sorted(r["lead_days"] for r in good)
    L = ["# Finnish lab-equipment calls: how many are grant-funded, and was the grant public first?\n",
         "Population: every Finnish call on TED with main product code 38*, 1 Jan 2025 to 28 Nov 2026. Acceptance rule as in `sources/visibility.py`. Development numbers.\n",
         "| Step | Calls |", "|---|---|", f"| Finnish lab-equipment calls on TED | {pop} |",
         f"| ... with a Money mark (EU-funds field, or the text states a funder or funded project) | {len(us)} ({100 * len(us) / pop:.0f}%) |",
         f"| ... a public page of the grant or project found and its quote verified{' (hand-checked)' if hc else ' (not yet hand-checked)'} | {len(good)} |",
         f"| ... dated at least 90 days before the call | **{len(seen)}** ({100 * len(seen) / pop:.0f}% of all calls, {100 * len(seen) / max(1, len(us)):.0f}% of the grant-funded ones) |", ""]
    if leads:
        L += [f"- Lead of the verified traces (n = {len(leads)}): median {statistics.median(leads):.0f} days, range {leads[0]} to {leads[-1]}.",
              "- Where the grant was public: " + ", ".join(f"{k}: {v}" for k, v in collections.Counter(r["source_type"] for r in good).most_common()) + "."]
    L += ["- Not accepted by the rule: " + (", ".join(f"{k}: {v}" for k, v in why.most_common()) or "none") + "."]
    if hc:
        L += ["- Set aside in the hand check: " + (", ".join(f"{k}: {v}" for k, v in collections.Counter(r["hand_check"] for r in rows if r["hand_check"] != "ok").most_common()) or "none") + "."]
    L += ["", "## The verified traces\n"]
    for r in sorted(good, key=lambda r: r["published"]):
        L += [f"- **{r['buyer'][:50]}**: {r['trace_date']} {(r['event'] or '')[:110]} → call {r['published']} \"{r['title'][:70]}\" (TED {r['unit_id'][1:]}), **{r['lead_days']} days**. "
              f"\"{(r['quote'] or '')[:190]}\" [{r['source_type']}]({r['source_url']})"]
    open(os.path.join(HERE, "RESULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:14]))


if __name__ == "__main__":
    {"units": units, "collect": collect, "score": score}[sys.argv[1]]()
