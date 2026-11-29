#!/usr/bin/env python3
"""Re-verify the evidence finder's unverified answers with two more fetchers (added after the exam; predictions and rules unchanged).

The quote rule stays word for word. Tiers, recorded per answer so every number can still be given with the plain fetcher alone:
  tier 1   plain fetch (the original check; already recorded in the collector files)
  tier 2h  the cited page is a Hilma notice (hankintailmoitukset.fi .../enotice/<id>): the quote is matched against that notice's
           official eForms XML from the Hilma API (tags removed, both sides through verify._canon). The page itself is script-rendered.
  tier 2   any other page: the rendering fetch (sources/fetch2.py: Parallel Extract API, scripts run, PDF tables read; markup removed
           from both sides).
Which answers: collector answers with a labelled raw answer (a route label; for completion: COMPLETED or NOT_YET) that names the
building, has a quote and a URL, and failed tier 1. Acceptance after re-verification = the original acceptance rule with "quote found"
meaning found at any tier.

Reports, before and after side by side (eval_v3/reverify_tier2.md, .json):
  exam A re-score (frozen predictions eval_v3/test_run/predictions.json, the rule of eval_v3/rescore_with_collector.py);
  practice agreement (collector accepted label vs the agents' label, where both are known);
  completion check (verified opening dates; within ±3 months of the population date).

    python -m eval_v3.reverify_tier2
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, "route_test")):
    if p not in sys.path:
        sys.path.insert(0, p)

import verify as V  # noqa: E402

OUT = os.path.join(HERE, "reverify_tier2.json")


def hilma_xml_text(url: str) -> str | None:
    m = re.search(r"hankintailmoitukset\.fi/.*?/enotice/(\d+)", url or "")
    if not m:
        return None
    from eval_v3 import pipeline as P
    x = P.fetch_notice_xml(m.group(1))
    return re.sub(r"<[^>]+>", " ", x) if x else None


def check(url: str, quote: str) -> tuple[bool, str, str]:
    if not url or not quote:
        return False, "", "no url or quote"
    t = hilma_xml_text(url)
    if t is not None:
        return (V.quote_in(quote, V._canon(t)), "2h", "Hilma eForms XML")
    from sources.fetch2 import check_quote
    ok, tier, note = check_quote(url, quote, plain_first=False)
    return ok, ("2" if ok else ""), note


def items() -> list[dict]:
    out = []
    for split in ("test", "train"):
        for f in sorted(glob.glob(os.path.join(HERE, "truth", "collector", split, "*.json"))):
            d = json.load(open(f))
            col = d.get("collector") or {}
            ev = (d.get("evidence") or [{}])[0]
            names = "names_building yes" in (d.get("notes") or "")
            if col.get("raw_label") not in (None, "UNKNOWN") and not col.get("verified") and names and ev.get("quote") and ev.get("url"):
                out.append({"kind": "route_" + split, "unit_id": d["unit_id"], "raw": col["raw_label"], "url": ev["url"], "quote": ev["quote"]})
    for f in sorted(glob.glob(os.path.join(HERE, "truth", "collector", "completion", "*.json"))):
        d = json.load(open(f))
        raw = d.get("raw") or {}
        if (raw.get("status") in ("COMPLETED", "NOT_YET") and raw.get("names_building") == "yes" and not d.get("verified")
                and raw.get("quote") and raw.get("source_url")):
            out.append({"kind": "completion", "unit_id": d["unit_id"], "raw": raw.get("status"), "opened_on": raw.get("opened_on"),
                        "population_date": d.get("population_date"), "url": raw["source_url"], "quote": raw["quote"]})
    return out


def ym(s):
    m = re.match(r"(\d{4})-(\d{2})(?:-(\d{2}))?", s or "")
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3) or 15)) if m else None


def main() -> int:
    its = items()
    with ThreadPoolExecutor(max_workers=8) as pool:
        for it, (ok, tier, note) in zip(its, pool.map(lambda i: check(i["url"], i["quote"]), its)):
            it.update({"verified": ok, "tier": tier, "note": note[:160]})
    new = {(i["kind"], i["unit_id"]): i for i in its if i["verified"]}
    rep = {"run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), "checked": len(its),
           "newly_verified": {k: sum(1 for i in its if i["kind"] == k and i["verified"]) for k in ("route_test", "route_train", "completion")},
           "checked_by_kind": {k: sum(1 for i in its if i["kind"] == k) for k in ("route_test", "route_train", "completion")},
           "by_tier": {t: sum(1 for i in its if i["tier"] == t and i["verified"]) for t in ("2h", "2")}, "items": its}

    # exam A re-score, frozen predictions, same rule; collector label now also accepted at tier 2
    from eval_v3.score_test import NOT_SCORED, label_of, score_buildings
    from eval_v3 import rescore_with_collector as RC
    run = json.load(open(os.path.join(HERE, "test_run", "predictions.json")))
    t1, _ = RC.merged_truths()
    t2 = dict(t1)
    for (kind, uid), i in new.items():
        if kind == "route_test" and label_of(t2.get(uid, {})) in NOT_SCORED | {"UNKNOWN"}:
            t2[uid] = {"unit_id": uid, "label": i["raw"], "evidence": [{"url": i["url"], "quote": i["quote"], "opened": True}],
                       "notes": f"collector answer verified at tier {i['tier']} (re-verification after the exam)"}
    s1, s2 = score_buildings(run["buildings"], t1), score_buildings(run["buildings"], t2)
    keep = lambda s: {k: v for k, v in s.items() if k != "rows"} | {"scored_rows": [r for r in s["rows"] if r["truth"] not in NOT_SCORED]}
    rep["exam_a"] = {"before": keep(s1), "after": keep(s2)}

    # practice agreement
    from eval_v3.collect_truth import agent_truth
    def agree(with_tier2: bool):
        both = agr = 0
        dis = []
        for f in glob.glob(os.path.join(HERE, "truth", "collector", "train", "*.json")):
            d = json.load(open(f))
            lab = d.get("label")
            if lab in (None, "UNKNOWN") and with_tier2 and ("route_train", d["unit_id"]) in new:
                lab = new[("route_train", d["unit_id"])]["raw"]
            t = agent_truth(d["unit_id"], "train") or agent_truth(re.sub(r"^heldout_t\d+_", "", d["unit_id"]), "train")
            a = (t or {}).get("label", "-")   # E1's definition; earlier held-out buildings are stored without the heldout_tN_ prefix
            if lab not in (None, "UNKNOWN") and a not in ("UNKNOWN", "NOT_YET", "-", None):
                both += 1
                agr += lab == a
                if lab != a:
                    dis.append((d["unit_id"], a, lab))
        return {"both_known": both, "agree": agr, "disagreements": dis}
    rep["practice_agreement"] = {"before": agree(False), "after": agree(True)}

    # completion check
    def comp(with_tier2: bool):
        diffs = []
        for f in glob.glob(os.path.join(HERE, "truth", "collector", "completion", "*.json")):
            d = json.load(open(f))
            st, op = d.get("status"), d.get("opened_on")
            if st != "COMPLETED" and with_tier2 and ("completion", d["unit_id"]) in new and new[("completion", d["unit_id"])]["raw"] == "COMPLETED":
                st, op = "COMPLETED", new[("completion", d["unit_id"])]["opened_on"]
            if st == "COMPLETED" and ym(op):
                diffs.append((ym(op) - dt.date.fromisoformat(d["population_date"])).days / 30.44)
        diffs.sort()
        return {"verified_dates": len(diffs), "within_3_months": sum(abs(x) <= 3 for x in diffs),
                "median_months_off": round(diffs[len(diffs) // 2], 1) if diffs else None}
    rep["completion"] = {"before": comp(False), "after": comp(True)}
    json.dump(rep, open(OUT, "w"), ensure_ascii=False, indent=1)

    b, a = rep["exam_a"]["before"], rep["exam_a"]["after"]
    pa, pb = rep["practice_agreement"]["before"], rep["practice_agreement"]["after"]
    cb, ca = rep["completion"]["before"], rep["completion"]["after"]
    lines = ["# Re-verifying the evidence finder's answers with two more fetchers (after the exam)", "",
             "Generated by `python -m eval_v3.reverify_tier2`; rules in its docstring. The fetchers changed after the exam ran; the frozen "
             "predictions and the scoring rules did not. Every number is given with the plain fetcher alone (before) and with the new tiers (after).", "",
             f"- Answers re-checked (labelled, names the building, quote failed the plain fetch): {len(its)} "
             f"({rep['checked_by_kind']}). Newly verified: {rep['newly_verified']}; by tier: Hilma XML {rep['by_tier']['2h']}, rendered page {rep['by_tier']['2']}.", "",
             "| Measure | Before (plain fetch) | After (plus Hilma XML and rendered page) |", "|---|---|---|",
             f"| Exam A: scored buildings (truth known) | {b['n_scored']} of 25 | {a['n_scored']} of 25 |",
             f"| Exam A: frozen v3 right (leaks excluded: {[r['unit_id'] for r in a['scored_rows'] if r.get('leak')]}) | "
             f"{sum(r['v3'] == r['truth'] for r in b['scored_rows'] if not r.get('leak'))} of {sum(not r.get('leak') for r in b['scored_rows'])} | "
             f"{sum(r['v3'] == r['truth'] for r in a['scored_rows'] if not r.get('leak'))} of {sum(not r.get('leak') for r in a['scored_rows'])} |",
             f"| Practice: collector and agents both known | {pa['both_known']} | {pb['both_known']} |",
             f"| Practice: they agree | {pa['agree']} of {pa['both_known']} | {pb['agree']} of {pb['both_known']} |",
             f"| Completion: verified opening dates | {cb['verified_dates']} | {ca['verified_dates']} |",
             f"| Completion: within ±3 months of the population date | {cb['within_3_months']} | {ca['within_3_months']} |",
             f"| Completion: median months off | {cb['median_months_off']} | {ca['median_months_off']} |", "",
             f"Practice disagreements after: {pb['disagreements']}", "",
             "Agreement uses E1's definition (`eval_v3/collect_truth.py`: the agents' label as written, UNKNOWN / NOT_YET / missing left out); "
             "a first version of this report missed the 8 earlier held-out buildings (stored without the `heldout_tN_` prefix) and gave 15 of 15 before, "
             "23 of 24 after; corrected before reporting. With the fix, before reproduces E1 (21 of 21).", "",
             "Exam A rows after (truth known):", ""]
    for r in a["scored_rows"]:
        lines.append(f"- {r['unit_id']}: truth {r['truth']}, frozen v3 {r['v3']}{' (leak: truth before the prediction date)' if r.get('leak') else ''}")
    open(os.path.join(HERE, "reverify_tier2.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[4:16]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
