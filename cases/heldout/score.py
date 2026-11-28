#!/usr/bin/env python3
"""Score the held-out ST02 test exactly as PROTOCOL.md / frozen_rule.json say.

Reads only frozen_rule.json and raw/*.json. Writes score.json and score.md next to this file.
    python cases/heldout/score.py
"""
from __future__ import annotations

import calendar
import datetime as dt
import glob
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RULE = json.load(open(os.path.join(HERE, "frozen_rule.json")))
AS_OF = dt.date.fromisoformat(RULE["evaluated_as_of"])
CALL_TYPES = {"ContractNotices"}          # Hilma main type of a call for competition
EARLY_SIGNAL_TYPES = {"PriorInformationNotices", "PriorInformationNotice", "MarketConsultation"}


def d(s: str) -> dt.date:
    return dt.date.fromisoformat(s[:10])


def month_end(ym: str) -> dt.date:
    y, m = int(ym[:4]), int(ym[5:7])
    return dt.date(y, m, calendar.monthrange(y, m)[1])


def add_months(day: dt.date, n: int) -> dt.date:
    y, m = divmod(day.month - 1 + n, 12)
    y += day.year
    m += 1
    return dt.date(y, m, min(day.day, calendar.monthrange(y, m)[1]))


# Anchor per case: the completion phrase each agent quoted, mapped by the frozen rule (PROTOCOL.md: last day of the
# stated period; spring 31 May, summer 31 Aug, autumn 30 Nov; a month its last day). Where a text gives both a completion
# and a later move-in date, the completion phrase is used. Written out by hand so every anchor can be audited.
ANCHORS = {
    "t1_hamina_neuvotonkoulu": ("otettavissa käyttöön elokuussa 2025", "2025-08-31"),
    "t1_janakkala_tervakoski": ("in the summer of 2025", "2025-08-31"),
    "t1_kouvola_inkeroinen": ("luovutetaan tilaajalle ... kesällä 2025", "2025-08-31"),
    "t1_lempaala_saaksjarvi": ("valmistuu kesällä 2025", "2025-08-31"),
    "t1_lieto_keskuskoulu": ("valmistuu keväällä 2026", "2026-05-31"),
    "t1_oulu_tuira": ("valmistuu kesällä 2025", "2025-08-31"),
    "t1_pori_itaporin_paivakoti": ("valmistuu marraskuussa 2025", "2025-11-30"),
    "t1_rovaniemi_vaaranlampi": ("valmistuu elokuussa 2025", "2025-08-31"),
    "t1_tampere_lamminpaa": ("valmistuu kesäkuun lopussa 2025", "2025-06-30"),
    "t1_ylojarvi_valo": ("valmistuvat kesällä 2026", "2026-08-31"),
    "t2_astra_abo": ("valmistuu syksyllä 2025", "2025-11-30"),
    "t2_liminga_koulukoti": ("valmistuu elokuussa 2025", "2025-08-31"),
    "t2_loviisa_pelastusasema": ("valmistuvan alkusyksystä 2025", "2025-11-30"),
    "t2_oulu_saari": ("avataan yleisölle marraskuussa 2025", "2025-11-30"),
    "t2_oys_f": ("valmista ... kesään 2025 mennessä", "2025-08-31"),
    "t2_tampere_virastotalo": ("valmistuvat kesällä 2026", "2026-08-31"),
    "t2_turku_paihde": ("valmistuu syksyllä 2025", "2025-11-30"),
}


def anchor_of(case_id: str) -> tuple[dt.date, str]:
    phrase, day = ANCHORS[case_id]
    return d(day), phrase


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (None, None)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (round(c - h, 3), round(c + h, 3))


def baseline_prob(made: dt.date, call: dt.date | None) -> float:
    """P(call inside a 17-month window starting at a uniform offset in [0, 36] months after made_as_of)."""
    if call is None:
        return 0.0
    lo_off, hi_off = RULE["baseline"]["offset_range_months"]
    L = RULE["baseline"]["window_len_months"]
    start0, start1 = add_months(made, lo_off), add_months(made, hi_off)
    # window [s, s+L] contains call  <=>  call-L <= s <= call
    a = max(start0, add_months(call, -L))
    b = min(start1, call)
    span = (start1 - start0).days
    return max(0, (b - a).days) / span if span else 0.0


def classify(call: dt.date | None, upper: dt.date | None, w: tuple[dt.date, dt.date]) -> str:
    if call is not None:
        return "hit" if w[0] <= call <= w[1] else ("early" if call < w[0] else "late")
    if upper is not None:              # only an award is visible: the call came before it
        return "early" if upper < w[0] else "unknown_call_date"
    return "none"


def main() -> int:
    rows = []
    for path in sorted(glob.glob(os.path.join(HERE, "raw", "*.json"))):
        r = json.load(open(path))
        made = d(r["signal_knowable_at"])
        anc, anc_basis = anchor_of(os.path.basename(path)[:-5])
        P = RULE["primary_window_months"]
        S = RULE["secondary_window_months"]
        wp = (add_months(anc, P["from"]), add_months(anc, P["to"]))
        ws = (add_months(anc, S["from"]), add_months(anc, S["to"]))
        fm = r.get("first_match") or None
        call = upper = None
        if fm:
            t = fm.get("main_type") or fm.get("type") or ""
            when = fm.get("date_published") or fm.get("date")
            if t in CALL_TYPES:
                call = d(when)
            elif t in EARLY_SIGNAL_TYPES:
                fm = dict(fm, early_signal_only=True)   # a PIN or market dialogue is not the call
            else:
                upper = d(when)
        route = (r.get("buying_route") or {})
        fw = route.get("verdict") in ("FRAMEWORK", "DPS") and bool(route.get("own_frameworks_or_dps") or route.get("joint_frameworks_naming_buyer"))
        cp, cs = classify(call, upper, wp), classify(call, upper, ws)
        if cp == "none" and wp[1] > AS_OF:
            cp = "none_window_open"     # not yet a miss (C11): reported, counted as no hit
        rows.append({
            "id": os.path.basename(path)[:-5], "project": r["project"], "buyer": r["buyer"],
            "made_as_of": made.isoformat(), "stated": r["stated_completion"].get("text", "")[:160],
            "anchor": anc.isoformat(), "anchor_basis": anc_basis,
            "early_signal": (fm.get("date_published") or fm.get("date")) if fm and fm.get("early_signal_only") else None, "window_primary": [x.isoformat() for x in wp], "window_secondary": [x.isoformat() for x in ws],
            "call_date": call.isoformat() if call else None, "award_only_date": upper.isoformat() if upper else None,
            "match_title": fm.get("title") if fm else None, "match_notice": fm.get("notice_number") if fm else None,
            "category_primary": cp, "category_secondary": cs,
            "framework_label": bool(fw and cp == "none"), "route_verdict": route.get("verdict"),
            "lead_days": (call - made).days if call else None,
            "baseline_p": round(baseline_prob(made, call), 3),
            "window_closed": wp[1] <= AS_OF,
        })
    n = len(rows)
    hp = sum(r["category_primary"] == "hit" for r in rows)
    hs = sum(r["category_secondary"] == "hit" for r in rows)
    followed = [r for r in rows if r["call_date"] or r["award_only_date"]]
    leads = sorted(r["lead_days"] for r in rows if r["lead_days"] is not None)
    med = leads[len(leads) // 2] if len(leads) % 2 else (sum(leads[len(leads) // 2 - 1:len(leads) // 2 + 1]) / 2 if leads else None)
    base = sum(r["baseline_p"] for r in rows) / n if n else 0
    nf = [r for r in rows if not r["framework_label"]]
    hp_nf = sum(r["category_primary"] == "hit" for r in nf)
    rate = hp / n if n else 0
    passed = rate >= RULE["pass"]["min_hit_rate"] and rate - base >= RULE["pass"]["min_margin_over_baseline"]
    # conditional view: among cases where a named call is visible, where did it land?
    with_call = [r for r in rows if r["category_primary"] not in ("none", "none_window_open")]
    out = {
        "rule": RULE, "n": n, "all_windows_closed": all(r["window_closed"] for r in rows),
        "hit_primary": hp, "hit_primary_rate": round(rate, 3), "hit_primary_ci95": wilson(hp, n),
        "hit_secondary": hs, "hit_secondary_rate": round(hs / n, 3) if n else None, "hit_secondary_ci95": wilson(hs, n),
        "followed": len(followed), "followed_rate": round(len(followed) / n, 3) if n else None,
        "median_lead_days": med, "lead_days": leads, "negative_leads": sum(x < 0 for x in leads), "bid_window_median_days": 30,
        "baseline_rate": round(base, 3), "pass": passed,
        "sensitivity_excl_framework": {"n": len(nf), "hit_primary": hp_nf},
        "given_visible_call": {"n": len(with_call), "hit_primary": hp, "categories": {c: sum(r["category_primary"] == c for r in with_call) for c in ("hit", "early", "late", "unknown_call_date")}},
        "cases": rows,
    }
    json.dump(out, open(os.path.join(HERE, "score.json"), "w"), ensure_ascii=False, indent=1)

    L = ["# Held-out ST02 test: score", "",
         f"Scored by `score.py` with the frozen rule in `frozen_rule.json` (protocol: `PROTOCOL.md`). Evaluated as of {AS_OF}.", "",
         "| Metric | Result |", "|---|---|",
         f"| Cases | {n} (all windows closed: {out['all_windows_closed']}) |",
         f"| Hit, primary window (−14..+3 months) | {hp}/{n} = {rate:.0%} (95% CI {out['hit_primary_ci95'][0]:.0%}–{out['hit_primary_ci95'][1]:.0%}) |",
         f"| Hit, secondary window (−9..0 months) | {hs}/{n} |",
         f"| A named furniture call or award visible by {AS_OF} | {len(followed)}/{n} |",
         f"| Lead, statement → call | {leads} days ({sum(x < 0 for x in leads)} negative: the call came before the statement) vs a 30-day median bid window |",
         f"| Random-offset baseline | {base:.0%} |",
         f"| Pre-registered pass (≥50% and ≥15 pts over baseline) | {'PASS' if passed else 'NOT SHOWN'} |",
         f"| Among cases with a visible call | {out['given_visible_call']['categories']} |",
         "", "| Case | Stated (as of) | Anchor | Primary window | Call | Result |", "|---|---|---|---|---|---|"]
    for r in rows:
        callv = r["call_date"] or (f"award {r['award_only_date']}" if r["award_only_date"] else "none found")
        L.append(f"| {r['project']} ({r['buyer']}) | {r['made_as_of']} | {r['anchor']} | {r['window_primary'][0]}..{r['window_primary'][1]} | {callv} | {r['category_primary']} |")
    open(os.path.join(HERE, "score.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
