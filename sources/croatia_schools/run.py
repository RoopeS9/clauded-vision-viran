#!/usr/bin/env python3
"""Croatian school projects: construction call -> furniture call by grant number (protocol: PROTOCOL.md).

    python -m sources.croatia_schools.run
"""
from __future__ import annotations

import collections
import datetime as dt
import gzip
import json
import os
import re
import statistics

HERE = os.path.dirname(os.path.abspath(__file__))
CALLS = os.path.join(os.path.dirname(HERE), "grant_chain", "calls.json.gz")
END = dt.date(2026, 11, 28)
PAT = re.compile(r"NPOO[.\s]*C3[.\s]*1[.\s]*R1[-\s]*I2[.\s]*01[.\-\s]*(?:(V\d)[.\-\s]*)?(\d{4})", re.I)


def q(xs, p):
    return xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))] if xs else None


def main() -> None:
    calls = [c for c in json.load(gzip.open(CALLS, "rt")) if c["country"] == "HRV"]
    proj = collections.defaultdict(list)
    for c in calls:
        keys = {((m.group(1) or "V0").upper(), m.group(2)) for s in c["ids"] for m in PAT.finditer(s or "")}
        for k in keys:
            proj[k].append((dt.date.fromisoformat(c["date"]), c["cpv"][:2], c["buyer"], c["pub"]))
    rows = []
    for (ver, num), v in sorted(proj.items()):
        cons = sorted((d, b, p) for d, div, b, p in v if div == "45")
        furn = sorted((d, b, p) for d, div, b, p in v if div == "39")
        rows.append({"project": f"NPOO.C3.1.R1-I2.01.{'' if ver == 'V0' else ver + '.'}{num}", "number": int(num),
                     "buyer": (cons or furn or [(None, v[0][2], None)])[0][1], "calls": len(v),
                     "t0": cons[0][0].isoformat() if cons else None, "t0_pub": cons[0][2] if cons else None,
                     "furniture_first": furn[0][0].isoformat() if furn else None, "furniture_pub": furn[0][2] if furn else None,
                     "furniture_calls": len(furn), "construction_calls": len(cons),
                     "lag_days": (furn[0][0] - cons[0][0]).days if cons and furn else None})
    both = [r for r in rows if r["lag_days"] is not None]
    after = [r for r in both if r["lag_days"] > 0]
    lags = sorted(r["lag_days"] for r in after)
    even = sorted(r["lag_days"] for r in after if r["number"] % 2 == 0)
    odd = [r["lag_days"] for r in after if r["number"] % 2 == 1]
    lo, hi = (q(even, .10), q(even, .90)) if even else (None, None)
    inside = sum(lo <= d <= hi for d in odd) if even else 0
    has_t0 = [r for r in rows if r["t0"]]
    def within(months):
        elig = [r for r in has_t0 if (END - dt.date.fromisoformat(r["t0"])).days >= months * 30.44]
        return sum(1 for r in elig if r["lag_days"] is not None and 0 < r["lag_days"] <= months * 30.44), len(elig)
    w12, w18 = within(12), within(18)
    waiting = [r for r in has_t0 if not r["furniture_first"]]
    fc = []
    for r in waiting:
        t0 = dt.date.fromisoformat(r["t0"])
        a, b = t0 + dt.timedelta(days=lo), t0 + dt.timedelta(days=hi)
        fc.append(dict(r, window_from=a.isoformat(), window_to=b.isoformat(),
                       status="window ahead" if a > END else ("inside window" if b >= END else "window passed")))
    json.dump({"projects": rows, "window_days": [lo, hi], "forecasts": fc}, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
    p_order = len(after) / len(both) if both else 0
    p_win = inside / len(odd) if odd else 0
    L = ["# Croatia, school building grants: construction call → furniture call, by grant number\n",
         "Protocol and pass lines: `PROTOCOL.md` (committed before any timing was looked at). One run.\n",
         f"- Croatian calls with a grant identifier: {len(calls)}; school-programme projects: **{len(rows)}**; with a construction call: {len(has_t0)}; "
         f"with a furniture call: {sum(1 for r in rows if r['furniture_first'])}; with both: **{len(both)}**.", "",
         "| Measure | Result | Pass line | |", "|---|---|---|---|",
         f"| Power: projects with both calls | {len(both)} | at least 30 | **{'pass' if len(both) >= 30 else 'fail'}** |",
         f"| Order: furniture call after the construction call | {len(after)} of {len(both)} ({100 * p_order:.0f}%) | at least 80% | **{'pass' if p_order >= .8 else 'fail'}** |",
         f"| Window from even-numbered projects (n = {len(even)}): {lo} to {hi} days after the construction call; odd-numbered projects inside it | "
         f"{inside} of {len(odd)} ({100 * p_win:.0f}%) | at least 60% | **{'pass' if p_win >= .6 else 'fail'}** |", ""]
    if lags:
        L += [f"- Days from the construction call to the first furniture call (n = {len(lags)}): median **{statistics.median(lags):.0f}** "
              f"(about {statistics.median(lags) / 30.44:.0f} months), middle half {q(lags, .25)} to {q(lags, .75)}, range {lags[0]} to {lags[-1]}.",
              f"- Projects whose construction call is at least 12 months old: {w12[0]} of {w12[1]} published a furniture call within 12 months; "
              f"at least 18 months old: {w18[0]} of {w18[1]} within 18 months.",
              f"- Furniture calls per project that has any: median {statistics.median([r['furniture_calls'] for r in rows if r['furniture_calls']]):.0f}.", ""]
    L += [f"## Forecasts: {len(fc)} school projects with a construction call and no furniture call yet\n",
          f"Expected furniture call between t0 + {lo} and t0 + {hi} days. Right if a furniture call with the project number is published inside the window.\n",
          f"- Window still ahead: {sum(f['status'] == 'window ahead' for f in fc)}; inside the window today: {sum(f['status'] == 'inside window' for f in fc)}; "
          f"window passed with no call on TED: {sum(f['status'] == 'window passed' for f in fc)}.", "",
          "| Project | Buyer | Construction call | Furniture expected |  |", "|---|---|---|---|---|"]
    for f in sorted(fc, key=lambda f: f["window_from"]):
        if f["status"] != "window passed":
            L.append(f"| {f['project']} | {f['buyer'][:60]} | {f['t0']} ({f['t0_pub']}) | {f['window_from']} to {f['window_to']} | {f['status']} |")
    open(os.path.join(HERE, "RESULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:22]))


if __name__ == "__main__":
    main()
