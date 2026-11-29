#!/usr/bin/env python3
"""Automatic forecasts (no hand steps): population buildings not open yet whose furniture window (v2) is open now.

Pre-registered here, committed before the first run (one run; refuses if forecasts/open_windows_<date>.json exists):
  Units: eval_v3/units.json buildings whose completion check (eval_v3/truth/collector/completion/<unit>.json) says NOT_YET with a
         verified quote (found word for word on the fetched page) and a stated opening month; minus units used to fit or test window
         v2 (eval_v3/st02_window_check.json, eval_v3/window_v2_test.json).
  Completion: the stated opening month, day 15 (the v2 test's rule for month precision).
  Window: v2 = completion − 12 months .. completion (eval_v3/WINDOW_V2.md). Light: v2 light (green from 6 months before the window).
  Door: the frozen v3 route (eval_v3/rules.py predict_v3) and club check, plus the named club's own notice (forecasts/club_terms.py).
  Same-day check: Hilma furniture notices by the building's buyer IDs since completion − 24 months, and TED CPV 39 notices with the
         buyer's name; a notice "names the building" if its title or description contains the building's name stem
         (eval_v3/shopping_list.stems). If one does, the card says "already published" with its date and whether it fell inside v2;
         such a card is not an open forecast. The v2 test's rows carry notice IDs, not unit IDs: a building whose first named notice
         is one of the v2-test purchases is marked "excluded (used to test window v2)".
  Scoring (later): an open forecast is right if the first furniture purchase that names the building (call, award, or club-order
         decision) is dated inside its v2 window; wrong if it is dated outside; unknown if nothing public names the building by
         completion + 3 months.

    python -m forecasts.open_windows      # writes forecasts/open_windows_<today>.json and forecasts/OPEN_WINDOWS.md
"""
from __future__ import annotations

import datetime as dt
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, "live"), os.path.join(ROOT, "route_test")):
    if p not in sys.path:
        sys.path.insert(0, p)

TODAY = dt.date.today()


def months_before(d: dt.date, m: int) -> dt.date:
    y, mo = divmod(d.month - 1 - m, 12)
    day = min(d.day, [31, 29 if (d.year + y) % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo])
    return dt.date(d.year + y, mo + 1, day)


def used_for_v2() -> set[str]:
    out = {r["unit_id"] for r in json.load(open(os.path.join(ROOT, "eval_v3", "st02_window_check.json")))}
    t = json.load(open(os.path.join(ROOT, "eval_v3", "window_v2_test.json")))
    out |= {r.get("unit_id") for r in t.get("rows", []) if r.get("unit_id")}
    return out


def candidates() -> list[dict]:
    units = {u["unit_id"]: u for u in json.load(open(os.path.join(ROOT, "eval_v3", "units.json")))}
    skip = used_for_v2()
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "eval_v3", "truth", "collector", "completion", "*.json"))):
        d = json.load(open(f))
        if d.get("status") != "NOT_YET" or not d.get("verified") or not re.match(r"\d{4}-\d{2}", d.get("opened_on") or ""):
            continue
        uid = d["unit_id"]
        u = units.get(uid)
        if not u:
            continue
        y, m = int(d["opened_on"][:4]), int(d["opened_on"][5:7])
        comp = dt.date(y, m, int(d["opened_on"][8:10]) if len(d["opened_on"]) >= 10 else 15)
        out.append({"unit": u, "completion": comp, "quote": (d.get("raw") or {}).get("quote"), "source_url": (d.get("raw") or {}).get("source_url"),
                    "run_id": d.get("run_id"), "excluded_used_for_v2": uid in skip})
    return out


def main() -> int:
    out_json = os.path.join(HERE, f"open_windows_{TODAY}.json")
    if os.path.exists(out_json):
        raise SystemExit(f"{out_json} exists: this run has been made.")
    from eval_v3 import rules as R
    from eval_v3.shopping_list import stems
    from forecasts.make_forecasts import hilma_check, ted_check
    from forecasts.club_terms import club_terms
    import route_v3
    cards = []
    for c in candidates():
        u, comp = c["unit"], c["completion"]
        w0, w1 = months_before(comp, 12), comp
        light = "red" if TODAY > w1 else "green" if TODAY >= months_before(w0, 6) else "yellow"
        card = {"unit_id": u["unit_id"], "building": u["name"], "type": u.get("building_type"), "buyer": (u.get("buyer_names") or [""])[0],
                "business_ids": list(dict.fromkeys((u.get("owner_ids") or []) + (u.get("user_ids") or []))), "made_on": TODAY.isoformat(),
                "completion": comp.isoformat(), "quote": c["quote"], "source_url": c["source_url"], "evidence_run": c["run_id"],
                "window_v2": [w0.isoformat(), w1.isoformat()], "light_v2": light, "excluded_used_for_v2": c["excluded_used_for_v2"]}
        if c["excluded_used_for_v2"]:
            card["status"] = "excluded (used to fit or test window v2)"
            cards.append(card)
            continue
        try:
            p3 = R.predict_v3(dict(u, prediction_date=TODAY.isoformat()), TODAY.isoformat(), with_v2=False)
            cov = route_v3.summarize({"covered": p3["coverage"]["covered"], "systems": [dict(x, evidence_of_use=[{"type": t} for t in x["evidence_of_use"]])
                                                                                     for x in p3["coverage"]["systems"]]})
            card.update({"route_v3": p3["route"], "route_v3_why": p3["why"], "coverage": cov.get("summary"), "clubs": cov.get("systems")})
            named = (cov.get("systems") or [{}])[0] if cov.get("covered") == "yes" else {}
            if named.get("kind") == "FRAMEWORK":
                t = club_terms(named["owner"], named["title"], as_of=TODAY.isoformat())
                card["club_terms"] = {"status": t["status"], "quotes": sum((q["quotes"] for q in t["term_quotes"]), [])[:3],
                                      "source": (t["term_quotes"][-1]["url"] if t["term_quotes"] else None)}
        except Exception as ex:  # noqa: BLE001
            card.update({"route_v3": "ERROR", "route_v3_why": f"{type(ex).__name__}: {ex}"[:200]})
        excl = [w.lower() for w in re.findall(r"[a-zåäöA-ZÅÄÖ]{5,}", " ".join([u.get("municipality") or ""] + (u.get("buyer_names") or [])))]
        toks = stems([u["name"]] + list(u.get("aliases") or []), excl) or [u["name"].split()[0].lower()[:6]]
        since = months_before(comp, 24)
        h = hilma_check(card["business_ids"], since, toks)
        t = ted_check(card["buyer"], since, toks) if card["buyer"] else {"n": None, "naming_project": []}
        named_hits = sorted(h["naming_project"] + (t.get("naming_project") or []), key=lambda x: x["date"])
        card.update({"tokens": toks, "same_day_check": {"run_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
                                                        "hilma": h, "ted": t}})
        test_notices = {r["notice"] for r in json.load(open(os.path.join(ROOT, "eval_v3", "window_v2_test.json"))).get("rows", [])}
        if named_hits and any(re.search(r"enotice/(\d+)/", x.get("url") or "") and "EF-" + re.search(r"enotice/(\d+)/", x["url"]).group(1) in test_notices
                              for x in named_hits):
            card["status"] = "excluded (used to test window v2)"
            card["excluded_used_for_v2"] = True
        elif named_hits:
            first = named_hits[0]
            d = dt.date.fromisoformat(first["date"])
            card["status"] = "already published"
            card["first_named_notice"] = dict(first, inside_v2=w0 <= d <= w1)
        else:
            card["status"] = "open forecast"
        cards.append(card)
        print(f"{u['unit_id'][:40]:40s} completion {comp} v2 {w0}..{w1} light={light} route={card.get('route_v3')} status={card['status']}", flush=True)
    json.dump(cards, open(out_json, "w"), ensure_ascii=False, indent=1)
    render(cards)
    return 0


def render(cards: list[dict]) -> None:
    def f(d):
        return dt.date.fromisoformat(d).strftime("%-d %b %Y")
    open_ = [c for c in cards if c.get("status") == "open forecast"]
    pub = [c for c in cards if c.get("status") == "already published"]
    lines = ["# Automatic forecasts: buildings whose furniture window is open now", "",
             f"Made {f(cards[0]['made_on'])} by `python -m forecasts.open_windows` with no hand steps; rules in its docstring, committed before "
             "the run. Units: population buildings whose opening date was stated in a public source (quote found word for word on the fetched "
             "page) and that are not open yet; buildings used to fit or test window v2 are left out.", "",
             f"- Candidates: {len(cards)}; left out (used for v2): {sum(1 for c in cards if c.get('excluded_used_for_v2'))}; "
             f"already published: {len(pub)}; **open forecasts: {len(open_)}**.", "",
             "| Building | Buyer | Opens (stated) | Window v2 | Light | Door (frozen v3) | Status | Evidence |", "|---|---|---|---|---|---|---|---|"]
    for c in cards:
        if c.get("excluded_used_for_v2"):
            continue
        st = c["status"]
        if st == "already published":
            n = c["first_named_notice"]
            st = f"already published {f(n['date'])} ({'inside' if n['inside_v2'] else 'outside'} v2): [{n.get('title', '')[:50]}]({n.get('url') or ''})"
        lines.append(f"| {c['building']} | {c['buyer']} | {f(c['completion'])} | {f(c['window_v2'][0])} – {f(c['window_v2'][1])} | {c['light_v2']} | "
                     f"{c.get('route_v3')} | {st} | \"{(c.get('quote') or '')[:140]}\" ([source]({c.get('source_url')})) |")
    lines += ["", "Club lines (frozen check, then the club's own notice):", ""]
    for c in open_:
        ct = c.get("club_terms")
        lines.append(f"- **{c['building']}:** {c.get('coverage') or '—'}"
                     + (f" Club notice: {ct['status']}; " + " ".join(f'"{q}"' for q in ct["quotes"][:2]) if ct else ""))
    open(os.path.join(HERE, "OPEN_WINDOWS.md"), "w").write("\n".join(lines) + "\n")
    print("wrote forecasts/OPEN_WINDOWS.md")


if __name__ == "__main__":
    raise SystemExit(main())
