#!/usr/bin/env python3
"""Score the forecasts as their calls arrive (rule fixed on 29 Nov 2026, before any forward forecast could resolve).

    python -m forecasts.score_forward                 # writes forecasts/score_forward_<today>.json and prints the tally

Which forecasts: every open forecast in forecasts/forward_cards.json and forecasts/open_windows_2026-11-29.json (status "open forecast").
Resolution: the FIRST Hilma furniture notice published after 29 Nov 2026 by one of the building's buyer IDs whose title or description
  contains the building's name stem (the same matcher the cards used, eval_v3/shopping_list.stems; notices without a Finnish title are
  read from their XML, forecasts/make_forecasts.other_language). A club-order decision in minutes is not searched here; such
  forecasts stay open until read by hand.
Verdict: "right" if that notice is dated inside the card's window v2; "early" or "late" if outside; "open" if none yet and the window has
  not closed; "unknown" if none by window end + 3 months (nothing public: the forecast is not counted).
Every match is listed with its URL so a person can reject a wrong building (the matcher's known error: a town name matching another
  building); a rejection is recorded by hand in forecasts/score_forward_rejections.json ({unit_id: reason}) and never by changing this rule.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, os.path.join(ROOT, "live"), os.path.join(ROOT, "route_test")):
    if p not in sys.path:
        sys.path.insert(0, p)

MADE = dt.date(2026, 11, 29)


def forecasts() -> list[dict]:
    out = []
    for c in json.load(open(os.path.join(HERE, "forward_cards.json"))):
        if c["status"].startswith("open forecast"):
            out.append({"unit_id": c["unit_id"], "building": c["building"], "ids": c["business_ids"], "window": c["window_v2"], "source": "forward"})
    p = os.path.join(HERE, "open_windows_2026-11-29.json")
    if os.path.exists(p):
        for c in json.load(open(p)):
            if c.get("status") == "open forecast":
                out.append({"unit_id": c["unit_id"], "building": c["building"], "ids": c["business_ids"], "window": c["window_v2"], "source": "open_windows"})
    return out


def main() -> int:
    from eval_v3 import coverage as C
    from eval_v3 import pipeline as P
    from eval_v3.shopping_list import stems
    from forecasts.make_forecasts import other_language
    units = {u["unit_id"]: u for f in ("forward_units.json",) if os.path.exists(os.path.join(HERE, f)) for u in json.load(open(os.path.join(HERE, f)))}
    units.update({u["unit_id"]: u for u in json.load(open(os.path.join(ROOT, "eval_v3", "units.json")))})
    rej_p = os.path.join(HERE, "score_forward_rejections.json")
    rejected = json.load(open(rej_p)) if os.path.exists(rej_p) else {}
    today = dt.date.today()
    rows = []
    for f in forecasts():
        u = units.get(f["unit_id"], {"name": f["building"], "aliases": [], "municipality": "", "buyer_names": []})
        excl = [w.lower() for w in re.findall(r"[a-zåäöA-ZÅÄÖ]{5,}", " ".join([u.get("municipality") or ""] + list(u.get("buyer_names") or [])))]
        toks = stems([u.get("name") or f["building"]] + list(u.get("aliases") or []), excl)
        w0, w1 = (dt.date.fromisoformat(x) for x in f["window"])
        hit = None
        if toks:
            notes = C.own_notices(f["ids"], today.isoformat(), "furniture") + other_language(f["ids"], MADE, set())
            cand = sorted((n for n in notes if (n.get("datePublished") or "")[:10] > MADE.isoformat()
                           and any(t in ((n.get("titleFi") or "") + " " + (n.get("descriptionFi") or "")).lower() for t in toks)),
                          key=lambda n: n["datePublished"])
            if cand and f["unit_id"] not in rejected:
                n = cand[0]
                hit = {"date": n["datePublished"][:10], "title": (n.get("titleFi") or "")[:120], "url": P.notice_url(n)}
        if hit:
            d = dt.date.fromisoformat(hit["date"])
            verdict = "right" if w0 <= d <= w1 else "early" if d < w0 else "late"
        elif not toks:
            verdict = "open (no name stem: read by hand)"
        else:
            verdict = "unknown" if today > w1 + dt.timedelta(days=91) else "open"
        rows.append(dict(f, tokens=toks, match=hit, verdict=verdict, rejected=rejected.get(f["unit_id"])))
    tally = {}
    for r in rows:
        tally[r["verdict"]] = tally.get(r["verdict"], 0) + 1
    out = {"scored_on": today.isoformat(), "rule": "forecasts/score_forward.py (docstring)", "tally": tally, "rows": rows}
    json.dump(out, open(os.path.join(HERE, f"score_forward_{today}.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps(tally, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
