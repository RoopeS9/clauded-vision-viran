#!/usr/bin/env python3
"""Light-based score for the held-out ST02 cases (both rounds). EXPLORATORY, defined after the outcomes were seen.

Not pre-registered. The window score (score.py, r2/score.py) stays the headline. This asks the supplier's question:
was the traffic light already green, for at least one month, when the furniture call came?

Light rule (verify.triage_light with schema/supplier_profile.fi_furniture.yaml; stage L3 is assumed met on made_as_of,
because every case is picked on a stated completion date):
  - green once the window opens within runway_months.max (6) months, and stays green until the window closes;
  - yellow before that; red once the window has closed;
  - never green before the statement's made_as_of (nothing is known earlier).
  green_from = max(made_as_of, window_open - 6 months); green_to = window_close.
The window per round is the one frozen for that round (r1: -14..+3, r2: -17..-8 months vs the anchor).

Reads score.json and r2/score.json (which carry made_as_of, window, call date) and the frozen rules.
Writes light_score.json and light_score.md next to this file.     python cases/heldout/light_score.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, ROOT)
from score import add_months, wilson  # noqa: E402
import verify  # noqa: E402  (months_between, triage_light: the rule is imported, not re-typed)
import yaml  # noqa: E402

AS_OF = dt.date(2026, 11, 28)
PROFILE = yaml.safe_load(open(os.path.join(ROOT, "schema", "supplier_profile.fi_furniture.yaml")))
RUNWAY = PROFILE["runway_months"]["max"]          # 6
LEAD_MIN_DAYS = 30                                # "in time" = green at least 1 month (30 days) before the call
d = dt.date.fromisoformat

# Did the buyer buy furniture through a DPS / framework a supplier could have joined? Hand-labelled from each raw file's
# buying_route verdict and notes (basis quoted); everything not labelled is "no DPS/framework evidence found".
DPS_EVIDENCE = {
    "t1_oulu_tuira": "route verdict FRAMEWORK, 1 own framework/DPS of the city",
    "t1_tampere_lamminpaa": "route verdict FRAMEWORK, 3 own frameworks/DPSs of the city",
    "t2_astra_abo": "buyer publishes many call-off awards under Hansel's Toimitilakalusteet DPS (none names Astra)",
    "t3_kirkkonummi_gesterby": "route verdict FRAMEWORK, 3 own frameworks/DPSs; life-cycle contract (YIT)",
    "t3_nurmijarvi_lepsama": "later Nurmijarvi DPS awards name other schools (Hansel DPS)",
    "t3_kokkola_piispanmaki": "Kokkola bought its 2023 lukio furniture through the Hansel DPS (note in raw file)",
}


def light_on(day: dt.date, green_from: dt.date, win: tuple[dt.date, dt.date], made: dt.date) -> str:
    if day < made:
        return "none (before the statement)"
    if day > win[1]:
        return "red"
    return "green" if day >= green_from else "yellow"


def rows_for(rnd: int, js: dict, wkey):
    out = []
    for c in js["cases"]:
        made, win = d(c["made_as_of"]), tuple(d(x) for x in wkey(c))
        green_from = max(made, add_months(win[0], -RUNWAY))
        # same rule as verify.triage_light: green needs the window to open within RUNWAY months and not be closed
        never_green = win[1] < made
        call = d(c["call_date"]) if c.get("call_date") else None
        award = d(c["award_only_date"]) if c.get("award_only_date") else None
        row = {"round": rnd, "id": c["id"], "project": c["project"], "made_as_of": made.isoformat(),
               "window": [x.isoformat() for x in win], "green_from": None if never_green else green_from.isoformat(),
               "green_to": win[1].isoformat(), "window_category": c.get("category_primary") or c.get("category"),
               "route_verdict": c.get("route_verdict"), "call_date": call.isoformat() if call else None,
               "award_only_date": award.isoformat() if award else None}
        if call:
            row["light_on_call_day"] = "red (statement after the window closed)" if never_green else light_on(call, green_from, win, made)
            row["green_lead_days"] = None if never_green else (call - green_from).days
            row["naive_lead_days"] = (call - made).days
            if call < made:
                row["status"] = "late_signal"          # call before the statement (Saari)
            elif never_green:
                row["status"] = "never_green"          # statement came after the window had closed
            elif call < green_from:
                row["status"] = "too_early_yellow"
            elif (call - green_from).days >= LEAD_MIN_DAYS:
                row["status"] = "in_time"
            else:
                row["status"] = "green_under_1_month"
        elif award:
            row["status"] = "award_only"
            row["light_on_award_day"] = "red (statement after the window closed)" if never_green else light_on(award, green_from, win, made)
            row["green_days_before_award"] = None if never_green else (award - green_from).days
        else:
            end = min(win[1], AS_OF)
            if never_green:
                row["status"] = "never_green_no_call"
            elif green_from > AS_OF:
                row["status"] = "not_yet_green"
            elif win[1] > AS_OF:
                row["status"] = "pending_green"        # window still open on 28 Nov 2026: not a miss yet
            else:
                row["status"] = "false_green"
            if row["status"] in ("false_green", "pending_green"):
                row["green_days_timed"] = (end - green_from).days
                row["green_days_naive_to_window_close"] = (end - made).days
                row["green_days_naive_to_asof"] = (AS_OF - made).days
                if row["status"] == "false_green":
                    row["dps_evidence"] = DPS_EVIDENCE.get(c["id"])
        out.append(row)
    return out


def med(xs):
    xs = sorted(xs)
    n = len(xs)
    return None if not n else (xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2)


def q(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def mo(days):
    return None if days is None else round(days / 30.44, 1)


def main() -> int:
    s1 = json.load(open(os.path.join(HERE, "score.json")))
    s2 = json.load(open(os.path.join(HERE, "r2", "score.json")))
    rows = rows_for(1, s1, lambda c: c["window_primary"]) + rows_for(2, s2, lambda c: c["window"])
    n = len(rows)
    dated = [r for r in rows if r["call_date"]]
    award_only = [r for r in rows if r["status"] == "award_only"]
    visible = dated + award_only
    st = lambda *k: [r for r in rows if r["status"] in k]
    intime = st("in_time")
    k_all = len(intime)
    # in time among calls the light could have caught: dated calls made after the statement
    catchable = [r for r in dated if r["status"] != "late_signal"]
    false = st("false_green")
    pending = st("pending_green")
    fg_dps = [r for r in false if r["dps_evidence"]]
    fg_other = [r for r in false if not r["dps_evidence"]]
    never_nc = st("never_green_no_call")

    # naive baseline: green from made_as_of
    naive_in = [r for r in dated if r["naive_lead_days"] >= LEAD_MIN_DAYS]
    g_lead = [r["green_lead_days"] for r in dated if r["green_lead_days"] is not None and r["status"] in ("in_time", "green_under_1_month")]
    n_lead = [r["naive_lead_days"] for r in dated if r["status"] in ("in_time", "green_under_1_month")]
    fg_timed = sum(r["green_days_timed"] for r in false)
    fg_naive_w = sum(r["green_days_naive_to_window_close"] for r in false)
    fg_naive_a = sum(r["green_days_naive_to_asof"] for r in false)
    fg_dps_t = sum(r["green_days_timed"] for r in fg_dps)
    summary = {
        "evaluated_as_of": AS_OF.isoformat(), "status": "exploratory: defined after outcomes were seen; not pre-registered",
        "light_rule": {"profile": PROFILE["id"], "runway_months_max": RUNWAY, "min_green_lead_days": LEAD_MIN_DAYS,
                       "windows": {"round1": "-14..+3 months", "round2": "-17..-8 months"}},
        "n_cases": n,
        "in_time_dated": {"k": k_all, "n": len(dated), "ci95": wilson(k_all, len(dated)), "ids": [r["id"] for r in intime]},
        "in_time_catchable": {"k": k_all, "n": len(catchable), "ci95": wilson(k_all, len(catchable)),
                              "note": "dated calls published after the statement (excludes the call that came before it)"},
        "dated_by_status": {s: [r["id"] for r in dated if r["status"] == s] for s in ("in_time", "green_under_1_month", "too_early_yellow", "late_signal", "never_green")},
        "award_only": [r["id"] for r in award_only],
        "visible_total": len(visible),
        "false_green": {"n": len(false), "with_dps_evidence": [r["id"] for r in fg_dps], "without": [r["id"] for r in fg_other],
                        "green_months_timed_total": mo(fg_timed), "green_months_dps_only": mo(fg_dps_t)},
        "pending_green_window_open": [r["id"] for r in pending],
        "never_green_no_call": [r["id"] for r in never_nc],
        "naive": {"in_time_dated": {"k": len(naive_in), "n": len(dated)},
                  "median_green_wait_days_timed": med(g_lead), "median_green_wait_days_naive": med(n_lead),
                  "wait_days_timed_q": [q(g_lead, .25), q(g_lead, .75)], "wait_days_naive_q": [q(n_lead, .25), q(n_lead, .75)],
                  "wait_range_timed": [min(g_lead), max(g_lead)], "wait_range_naive": [min(n_lead), max(n_lead)],
                  "false_green_months_timed": mo(fg_timed), "false_green_months_naive_same_end": mo(fg_naive_w),
                  "false_green_months_naive_never_off": mo(fg_naive_a)},
    }
    json.dump({"summary": summary, "cases": rows}, open(os.path.join(HERE, "light_score.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    for r in rows:
        print(r["round"], r["id"], r["status"], r.get("green_lead_days"), r.get("naive_lead_days"), r["green_from"], r["call_date"] or r["award_only_date"])
    write_md(summary, rows)
    return 0


def write_md(S, rows):
    N = S["naive"]
    L = ["# Light-based score (exploratory)", "",
         "**Exploratory. Defined after the outcomes were seen (from the diagnosis pages); not pre-registered.** The window score "
         "(`score.md`, `r2/score.md`) stays the headline. Proposed as a pre-registered metric for round 3. Script: `light_score.py`.", "",
         f"Light rule: `verify.triage_light` with `schema/supplier_profile.fi_furniture.yaml` (green when the window opens within {RUNWAY} months, until it closes; "
         "never before the statement's `made_as_of`; stage L3 assumed met). Window of each round as frozen for it. "
         "**In time** = light green at least 30 days before the call.", "",
         "| Metric | Result |", "|---|---|",
         f"| Calls with a known date | {S['in_time_dated']['n']} (round 1: 4, round 2: 4); award-only cases (call date unknown): {len(S['award_only'])}; visible in all: {S['visible_total']} |",
         f"| **In time** (green ≥ 30 days before the call) | **{S['in_time_dated']['k']}/{S['in_time_dated']['n']}** dated calls (95% CI {S['in_time_dated']['ci95'][0]:.0%}–{S['in_time_dated']['ci95'][1]:.0%}) |",
         f"| Calls before the statement (late signal) | {len(S['dated_by_status']['late_signal'])}: {', '.join(S['dated_by_status']['late_signal'])} |",
         f"| Calls while the light was still yellow (too early for the rule) | {len(S['dated_by_status']['too_early_yellow'])}: {', '.join(S['dated_by_status']['too_early_yellow']) or 'none'} |",
         f"| Light green less than 30 days before the call | {len(S['dated_by_status']['green_under_1_month'])}: {', '.join(S['dated_by_status']['green_under_1_month']) or 'none'} |",
         f"| Statement came after the window had closed (never green) | {len(S['dated_by_status']['never_green'])}: {', '.join(S['dated_by_status']['never_green']) or 'none'} |",
         f"| False greens (green, window closed, no visible call) | {S['false_green']['n']}; with DPS/framework evidence {len(S['false_green']['with_dps_evidence'])}, without {len(S['false_green']['without'])} |",
         f"| Still green, window open on {S['evaluated_as_of']} (not a miss yet) | {len(S['pending_green_window_open'])}: {', '.join(S['pending_green_window_open'])} |",
         "", "## Naive baseline: green from the statement date", "",
         "| | Timed light (rule) | Naive (green from the statement) |", "|---|---|---|",
         f"| In time, dated calls | {S['in_time_dated']['k']}/{S['in_time_dated']['n']} | {N['in_time_dated']['k']}/{N['in_time_dated']['n']} |",
         f"| Median days green before the call (calls after the statement, light on) | {N['median_green_wait_days_timed']:.0f} (IQR {N['wait_days_timed_q'][0]:.0f}–{N['wait_days_timed_q'][1]:.0f}, range {N['wait_range_timed'][0]}–{N['wait_range_timed'][1]}) | {N['median_green_wait_days_naive']:.0f} (IQR {N['wait_days_naive_q'][0]:.0f}–{N['wait_days_naive_q'][1]:.0f}, range {N['wait_range_naive'][0]}–{N['wait_range_naive'][1]}) |",
         f"| Green months on false-green cases (sum over {S['false_green']['n']}) | {N['false_green_months_timed']} | {N['false_green_months_naive_same_end']} (same end: window close) / {N['false_green_months_naive_never_off']} (never switched off, to {S['evaluated_as_of']}) |",
         "", "The naive light is never later than the timed one, so it is in time at least as often. What the timing adds is a shorter wait on a green light "
         "and fewer months of green on buildings that never publish a call.", "",
         "## Per case", "", "| Round | Case | Statement | Green from | Call | Light on call day | Green lead (days) | Status |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        call = r["call_date"] or (f"award {r['award_only_date']}" if r["award_only_date"] else "none")
        L.append(f"| {r['round']} | {r['project'][:48]} | {r['made_as_of']} | {r['green_from'] or 'never'} | {call} | {r.get('light_on_call_day', r.get('light_on_award_day', ''))} | {r['green_lead_days'] if r.get('green_lead_days') is not None else ''} | {r['status']}{' (DPS evidence)' if r.get('dps_evidence') else ''} |")
    aw = [r for r in rows if r["status"] == "award_only"]
    L += ["", "## Reconciling the diagnosis' \"9 of 11 visible calls\"", "",
          "The 11 visible cases are the 8 dated calls plus 3 award-only cases (Vaaranlampi, Limingan koulukoti, Vanha Vaasa). 9 = the 6 dated calls "
          "that were in time + the 3 award-only cases whose light turned green before the award notice (" +
          ", ".join(f"{r['project'].split(' (')[0].split(',')[0][:24]}: {r['green_days_before_award']} days" for r in aw) +
          "). That reading counts the award date as if it were the call date. The call came before the award, on an unknown date, so the strict score is "
          "**6/8 dated calls**; the 3 award-only cases are shown separately and not scored. For Vaaranlampi the call came at most 136 days after the light "
          "turned green (the diagnosis page's \"at least 136 days\" is an upper bound, not a lower one).",
          "", "Ylöjärvi Valo and Tampere city hall still have open windows on the evaluation date (light still green, not a miss). "
          "Lepsämä's statement came after its window had closed (never green, no call found).",
          "", "False greens are counted only where the window has closed on 28 Nov 2026 and no named furniture call or award was found. "
          "\"DPS evidence\" means the raw file's buying-route verdict or notes show the buyer buying furniture through a DPS or framework; it is a hand label "
          "(`DPS_EVIDENCE` in the script, basis quoted there), not a verified fact about each building."]
    open(os.path.join(HERE, "light_score.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
