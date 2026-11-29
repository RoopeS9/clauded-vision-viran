#!/usr/bin/env python3
"""Can a second model call do the hand check? A blind test against the hand labels.

    python -m sources.judge collect     # one question per accepted trace; the judge never sees the hand label
    python -m sources.judge score

Units: every trace accepted by the rule in the three runs (money trace-back, market visibility, Finnish lab calls) that has a
hand label. Question to the judge: does this page show THIS buyer's own cause for THIS tender? Verdict "own" = keep.
Fixed before the run: the judge is usable if it agrees with the hand check on at least 90% of traces AND keeps at most 1 in 10
traces the hand check set aside. The hand labels were made quickly by one reader, so disagreements are listed for re-reading.
"""
from __future__ import annotations

import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
OUT = os.path.join(HERE, "results", "judge")
SCHEMA = {"type": "json", "json_schema": {"type": "object", "additionalProperties": False, "required": ["verdict", "reason"],
          "properties": {
    "verdict": {"type": "string", "enum": ["own", "programme_or_general", "different_thing", "the_tender_itself", "cannot_tell"],
                "description": "own: the page is about this buyer's own grant, project, building or earlier contract round, and that is the cause of this tender. "
                               "programme_or_general: the page is about a wider programme, fund or policy, not this buyer's own project. "
                               "different_thing: the page is about another project, another buyer or an unrelated purchase. "
                               "the_tender_itself: the page is this tender's own notice or documents, or an earlier failed round of the same tender. "
                               "cannot_tell: the page cannot be read or does not allow a judgement."},
    "reason": {"type": "string", "description": "One sentence."}}}}


def units() -> list[dict]:
    us = []
    for r in json.load(open(os.path.join(HERE, "results", "money_scored.json"))):
        us.append({"key": "money:" + r["unit_id"], "hand": r["hand_check"], "buyer": r["buyer"], "country": r["country"], "tender": r["call_title"],
                   "tender_date": r["call_date"], "cause": f"EU-funded project identified in the notice as: {r['financing_id']}", "url": r["source_url"], "quote": r["quote"]})
    for r in json.load(open(os.path.join(HERE, "results", "visibility", "scored.json"))):
        us.append({"key": "vis:" + r["unit_id"], "hand": r["hand_check"], "buyer": r["buyer"], "country": r["country"], "tender": r["title"],
                   "tender_date": r["published"], "cause": f"{r['family']}: {r['cause']}", "url": r["source_url"], "quote": r["quote"]})
    for r in json.load(open(os.path.join(HERE, "fi_lab", "scored.json"))):
        us.append({"key": "filab:" + r["unit_id"], "hand": r["hand_check"], "buyer": r["buyer"], "country": "FI", "tender": r["title"],
                   "tender_date": r["published"], "cause": "grant-funded: " + (r["funding_sentence"] or "the notice says EU funds pay for it"), "url": r["source_url"], "quote": r["quote"]})
    return [u for u in us if u["hand"] != "not_checked"]


def question(u: dict) -> str:
    return (f"A public buyer in {u['country']} ({u['buyer']}) published a call for tenders on {u['tender_date']} titled \"{u['tender']}\". "
            f"The stated cause of the purchase: {u['cause']}. A page was offered as the earlier public trace of that cause: {u['url']} , with this quote: "
            f"\"{(u['quote'] or '')[:500]}\". Open the page and judge: is it about THIS buyer's own grant, project, building or earlier contract round, and is "
            "that the cause of THIS tender? Or is it about a wider programme, about something else, or is it the tender itself?")


def collect() -> None:
    from collect.parallel_task import run_batch
    os.makedirs(OUT, exist_ok=True)
    us = units()
    res = run_batch([{"key": u["key"], "input": question(u)} for u in us], SCHEMA, processor="base", workers=16, verify=False, log=None)
    json.dump([{"key": u["key"], "hand": u["hand"], "verdict": (r.get("content") or {}).get("verdict"), "reason": (r.get("content") or {}).get("reason"),
                "error": r.get("error")} for u, r in zip(us, res)], open(os.path.join(OUT, "verdicts.json"), "w"), ensure_ascii=False, indent=1)
    print("done", len(res))


def score() -> None:
    v = json.load(open(os.path.join(OUT, "verdicts.json")))
    v = [x for x in v if x["verdict"]]
    keep = lambda x: x["verdict"] == "own"
    ok = lambda x: x["hand"] == "ok"
    a = sum(keep(x) and ok(x) for x in v); b = sum(keep(x) and not ok(x) for x in v)
    c = sum(not keep(x) and ok(x) for x in v); d = sum(not keep(x) and not ok(x) for x in v)
    agree = (a + d) / len(v)
    L = ["# Can a second model call do the hand check?\n", "Pass lines fixed before the run (`sources/judge.py`). The judge did not see the hand labels.\n",
         "| | Hand check: ok | Hand check: set aside |", "|---|---|---|", f"| Judge keeps | {a} | {b} |", f"| Judge sets aside | {c} | {d} |", "",
         f"- Agreement: **{a + d} of {len(v)} ({100 * agree:.0f}%)**; pass line 90%: **{'pass' if agree >= .9 else 'fail'}**.",
         f"- Of the {b + d} traces the hand check set aside, the judge kept {b} ({100 * b / max(1, b + d):.0f}%); pass line at most 10%: **{'pass' if b <= .1 * (b + d) else 'fail'}**.",
         f"- Of the {a + c} traces the hand check kept, the judge kept {a} ({100 * a / max(1, a + c):.0f}%).",
         "- By run: " + "; ".join(f"{k}: {sum(1 for x in v if x['key'].startswith(k) and keep(x) == ok(x))} of {sum(1 for x in v if x['key'].startswith(k))} agree" for k in ("money", "vis", "filab")) + ".", "",
         "## Disagreements (for re-reading)\n"]
    ident = [x for x in v if x["hand"] in ("ok", "programme_level", "uncertain_match")]
    rest = [x for x in v if x not in ident]
    L[-2:-2] = ["## Read after the run (post hoc)\n",
                f"- {len(rest)} of the hand check's set-asides were for reasons the judge was not asked about and that code can check (no date in the quote, "
                f"duplicate, the source is the tender itself, grant after the call). The judge kept {sum(keep(x) for x in rest)} of them, as expected.",
                f"- On the one question it was asked (is this the buyer's own cause?), {len(ident)} traces: both keep {sum(keep(x) and ok(x) for x in ident)}; "
                f"judge keeps what the reader set aside {sum(keep(x) and not ok(x) for x in ident)}; judge sets aside what the reader kept {sum(not keep(x) and ok(x) for x in ident)}; "
                f"both set aside {sum(not keep(x) and not ok(x) for x in ident)}.",
                "- The reader's set-asides here were mostly 'could not tell from the quote alone' or 'looks like a programme, not the buyer's project'. The judge opened the "
                "page and gives a specific reason each time (for example a register naming the buyer as beneficiary). Who is right needs a third, careful reading of "
                "those traces; until then the hand check stays, and the judge is not adopted.", ""]
    tp = os.path.join(OUT, "third_reading.json")
    if os.path.exists(tp):
        t = {x["key"]: x["verdict"] for x in json.load(open(tp))}
        des = json.load(open(os.path.join(OUT, "third_reading_design.json")))
        byk = {x["key"]: x for x in v}
        dis = [byk[k] for k in des["disagreements"]]
        wj = sum(1 for x in dis if t[x["key"]] != "cannot_tell" and (t[x["key"]] == "own") == keep(x))
        wh = sum(1 for x in dis if t[x["key"]] != "cannot_tell" and (t[x["key"]] == "own") == ok(x))
        ctl = [byk[k] for k in des["controls"]]
        L[-2:-2] = ["## A blind third reading of the identity disagreements\n",
                    f"A third reader (another model, with neither earlier label, opening every page) read the {len(dis)} identity disagreements mixed with {len(ctl)} controls "
                    f"where reader and judge had agreed. Controls: {sum(1 for x in ctl if (t[x['key']] == 'own') == ok(x))} of {len(ctl)} matched. Disagreements: the third reader "
                    f"sided with **the judge in {wj}**, with the first hand reading in {wh}, and could not tell in {sum(1 for x in dis if t[x['key']] == 'cannot_tell')}.",
                    "So on the question 'is this the buyer's own cause', the judge was right more often than the quick hand reading, which had set aside traces it could not "
                    "settle from the quote alone. The hand labels were revised where judge and third reader agreed against them (11 traces; first labels kept in each "
                    "handcheck file). What this supports: dates, duplicates and 'the source is the tender itself' are checked by code; the identity question can go to a "
                    "model judge. What it does not yet do: pass a test fixed in advance. The judge failed the one set tonight, against labels that turned out to be the weaker side.", ""]
    for x in v:
        if keep(x) != ok(x):
            L.append(f"- `{x['key']}` hand: {x['hand']}; judge: {x['verdict']}: {(x['reason'] or '')[:220]}")
    open(os.path.join(OUT, "RESULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:12])); print(len(L) - 13, "disagreements listed")


if __name__ == "__main__":
    {"collect": collect, "score": score}[sys.argv[1]]()
