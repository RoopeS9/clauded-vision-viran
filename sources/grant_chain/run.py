#!/usr/bin/env python3
"""Grant number as a building's ID (protocol: sources/grant_chain/PROTOCOL.md).

    python -m sources.grant_chain.run fetch
    python -m sources.grant_chain.run score
"""
from __future__ import annotations

import collections
import datetime as dt
import gzip
import json
import os
import re
import statistics
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "calls.json.gz")
START, END = dt.date(2024, 1, 1), dt.date(2026, 11, 28)
T0_FROM, T0_TO = dt.date(2025, 1, 1), dt.date(2025, 11, 28)
FITOUT = {"39": "furniture", "30": "IT hardware", "32": "AV and telecom", "33": "medical", "38": "lab", "37": "sports, music, play"}
TOKEN = re.compile(r"[A-Za-z0-9]+(?:[-./_][A-Za-z0-9]+)+")
MAX_BUYERS = 3


def ted(query: str, page: int) -> dict:
    body = json.dumps({"query": query, "fields": ["publication-number", "publication-date", "buyer-country", "buyer-name",
                                                   "classification-cpv", "eu-funds-financing-id-lot"],
                       "limit": 250, "page": page, "scope": "ALL"}).encode()
    for i in range(5):
        try:
            req = urllib.request.Request("https://api.ted.europa.eu/v3/notices/search", data=body, headers={"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=120))
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(5 * (i + 1))
    raise err


def flat(v) -> str:
    if isinstance(v, dict):
        return " ".join(flat(x) for x in v.values())
    if isinstance(v, list):
        return " ".join(flat(x) for x in v)
    return str(v or "")


def months():
    d = START
    while d <= END:
        nxt = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        yield d, min(nxt - dt.timedelta(days=1), END)
        d = nxt


def fetch() -> None:
    out, seen = [], set()
    for a, b in months():
        page = 1
        while True:
            q = (f"eu-funds-financing-id-lot=* AND notice-type=cn-standard AND publication-date>={a:%Y%m%d} AND publication-date<={b:%Y%m%d}")
            r = ted(q, page)
            ns = r.get("notices") or []
            for n in ns:
                pn = n["publication-number"]
                if pn in seen:
                    continue
                seen.add(pn)
                bc = n.get("buyer-country") or [""]
                out.append({"pub": pn, "date": n["publication-date"][:10], "country": bc[0] if isinstance(bc, list) else bc,
                            "buyer": flat(n.get("buyer-name")).split("  ")[0][:120], "cpv": (n.get("classification-cpv") or [""])[0],
                            "ids": list(dict.fromkeys(n.get("eu-funds-financing-id-lot") or []))})
            if len(ns) < 250:
                break
            page += 1
        print(f"{a:%Y-%m}", len(out), flush=True)
    json.dump(out, gzip.open(DATA, "wt"), ensure_ascii=False)
    print("calls", len(out))


def tokens(ids: list[str]) -> set[str]:
    out = set()
    for s in ids:
        for m in TOKEN.finditer(s or ""):
            t = m.group(0).upper().strip("-./_")
            if len(t) >= 8 and sum(ch.isdigit() for ch in t) >= 4:
                out.add(t)
    return out


def score() -> None:
    calls = json.load(gzip.open(DATA, "rt"))
    proj = collections.defaultdict(list)
    for c in calls:
        d = dt.date.fromisoformat(c["date"])
        for t in tokens(c["ids"]):
            proj[(c["country"], t)].append((d, c["cpv"][:2], c["buyer"].lower().strip(), c["pub"]))
    n_ids = len(proj)
    proj = {k: v for k, v in proj.items() if len({b for _, _, b, _ in v}) <= MAX_BUYERS}
    scored, rows = 0, []
    for (cc, t), v in proj.items():
        cons = sorted(d for d, div, _, _ in v if div == "45")
        if not cons or not (T0_FROM <= cons[0] <= T0_TO):
            continue
        t0 = cons[0]
        scored += 1
        after = sorted((d, div, p) for d, div, _, p in v if div in FITOUT and t0 < d <= t0 + dt.timedelta(days=365))
        before = sorted((d, div, p) for d, div, _, p in v if div in FITOUT and t0 - dt.timedelta(days=365) <= d < t0)
        same = [(d, div, p) for d, div, _, p in v if div in FITOUT and d == t0]
        if after or before or same:
            rows.append({"country": cc, "id": t, "t0": t0.isoformat(), "after": [(d.isoformat(), div, p) for d, div, p in after],
                         "before": [(d.isoformat(), div, p) for d, div, p in before], "same_day": len(same),
                         "lead_days": (after[0][0] - t0).days if after else None})
    json.dump(rows, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
    A = [r for r in rows if r["after"]]
    B = [r for r in rows if r["before"]]
    either = [r for r in rows if r["after"] or r["before"]]
    leads = sorted(r["lead_days"] for r in A)
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))] if xs else None
    L = ["# Grant number as a building's ID: result\n", "Protocol and pass lines: `PROTOCOL.md` (committed before the data was fetched). One run.\n",
         f"- TED calls with a grant identifier, {START} to {END}: {len(calls)}, in {len({c['country'] for c in calls})} countries.",
         f"- Identifiers found: {n_ids}; projects after dropping programme numbers (more than {MAX_BUYERS} buyers): {len(proj)}.",
         f"- Projects whose first construction call falls in {T0_FROM} .. {T0_TO} (scored): **{scored}**.", "",
         "| Fit-out call with the same grant number | Projects |", "|---|---|",
         f"| in the year **after** the construction call | **{len(A)}** |",
         f"| in the year **before** it (placebo) | {len(B)} |",
         f"| on either side | {len(either)} |", f"| on the same day as the construction call (not counted on either side) | {sum(1 for r in rows if r['same_day'])} |", ""]
    if leads:
        L += [f"- First fit-out call after the construction call (n = {len(leads)}): median **{statistics.median(leads):.0f} days**, middle half {q(leads, .25)} to {q(leads, .75)} (cut at 365).", ""]
        L += ["| Product | Projects with a call after | before | Median days after |", "|---|---|---|---|"]
        for div, name in FITOUT.items():
            a = [min((dt.date.fromisoformat(d) - dt.date.fromisoformat(r["t0"])).days for d, dv, _ in r["after"] if dv == div) for r in rows if any(dv == div for _, dv, _ in r["after"])]
            b = sum(1 for r in rows if any(dv == div for _, dv, _ in r["before"]))
            L.append(f"| {name} ({div}) | {len(a)} | {b} | {statistics.median(a):.0f} |" if a else f"| {name} ({div}) | 0 | {b} | |")
        L += ["", "| Country | Projects scored with a fit-out call | after | before |", "|---|---|---|---|"]
        byc = collections.defaultdict(lambda: [0, 0, 0])
        for r in either:
            byc[r["country"]][0] += 1; byc[r["country"]][1] += bool(r["after"]); byc[r["country"]][2] += bool(r["before"])
        big = {k: v for k, v in byc.items() if v[0] >= 5}
        for k, v in sorted(byc.items(), key=lambda kv: -kv[1][0])[:14]:
            L.append(f"| {k} | {v[0]} | {v[1]} | {v[2]} |")
        wins = sum(1 for v in big.values() if v[1] > v[2])
        L += ["", f"**Pass lines:** power (at least 30 projects with a fit-out call on either side): **{'pass' if len(either) >= 30 else 'fail'}** ({len(either)}); "
              f"order (after at least twice before): **{'pass' if len(A) >= 2 * len(B) and A else 'fail'}** ({len(A)} vs {len(B)}); "
              f"breadth (after larger in at least half of countries with 5+): **{'pass' if big and wins * 2 >= len(big) else 'fail'}** ({wins} of {len(big)}).", ""]
    else:
        L += [f"**Pass lines:** power: **fail** ({len(either)} projects with a fit-out call on either side).", ""]
    open(os.path.join(HERE, "RESULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"fetch": fetch, "score": score}[sys.argv[1]]()
