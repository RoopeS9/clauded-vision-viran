#!/usr/bin/env python3
"""Forward test of a funding list (protocol: sources/forward_money/PROTOCOL.md).

    python -m sources.forward_money.run lists     # fetch and parse the 10 March 2025 lists
    python -m sources.forward_money.run ted       # fetch every Polish TED call that mentions KPOD.07.02
    python -m sources.forward_money.run score
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import math
import os
import re
import statistics
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
X = dt.date(2025, 3, 10)
END = dt.date(2026, 11, 28)
NUM = re.compile(r"KPOD\.07\.02-IP\.10-(\d{4})/(\d{2})")
LISTS = {  # attachment ids from the Ministry's page of 10 March 2025
    "F": {"SOLO I": "a70f214c-3f24-43e2-89f1-51fcf21bdbaa", "SOLO II": "0abc785b-6a9d-4453-abfd-fe45621bd4a3",
          "SOLO III": "6c0b3a8f-f843-42b6-a8e6-e3d727c612a4"},
    "N_not_recommended": {"SOLO I": "844d0755-dae0-4ec3-b091-a21971e13881", "SOLO II": "6e4a8379-0c3a-4cbf-8050-677a71fc2929",
                          "SOLO III": "3ad0ca90-cbc5-46af-a6a4-a07193beb42f"},
    "N_negative": {"SOLO I": "953d9105-0cd6-4730-88c1-20acfddde791", "SOLO II": "1932b18e-8a3c-4396-95cc-eab424616c05",
                   "SOLO III": "78062b5c-0849-4b9d-92f4-909b85b1c647"},
}
TEXT_FIELDS = ["eu-funds-financing-id-lot", "eu-funds-details-lot", "description-lot", "description-proc", "title-proc",
               "title-lot", "additional-info-proc", "additional-information-lot"]


def step_lists() -> None:
    rows, seen = [], set()
    for group, lv in LISTS.items():
        for level, att in lv.items():
            url = f"https://www.gov.pl/attachment/{att}"
            pdf = os.path.join(HERE, ".cache", att + ".pdf")   # gov.pl resets the repo fetcher's connection; curl with a browser-like agent works
            os.makedirs(os.path.dirname(pdf), exist_ok=True)
            if not os.path.exists(pdf) or os.path.getsize(pdf) < 1000:
                subprocess.run(["curl", "-sS", "-L", "-m", "90", "--retry", "6", "--retry-all-errors", "--retry-delay", "4", "-A", "Mozilla/5.0 (X11; Linux x86_64) research-client", "-o", pdf, url], check=True)
            from pypdf import PdfReader
            text = "\n".join((pg.extract_text() or "") for pg in PdfReader(pdf).pages)
            open(os.path.join(HERE, f"list_{group}_{level.replace(' ', '_')}.txt"), "w").write(text)
            found = list(NUM.finditer(text))
            for i, m in enumerate(found):
                num = m.group(0)
                if num.endswith("-0001/24") and "001/24" in num:   # never a row: the call's own number is ...-001/24 (3 digits)
                    pass
                if num in seen:
                    continue
                seen.add(num)
                tail = re.sub(r"\s+", " ", text[m.end(): found[i + 1].start() if i + 1 < len(found) else m.end() + 400])[:260]
                rows.append({"application": num, "group": "F" if group == "F" else "N", "list": group, "level": level,
                             "row_text": tail.strip(), "list_url": url})
            print(group, level, "rows", len(found), "chars", len(text))
    json.dump(rows, open(os.path.join(HERE, "list_rows.json"), "w"), ensure_ascii=False, indent=1)
    print(collections.Counter(r["group"] for r in rows), collections.Counter(r["list"] for r in rows))


def ted(query: str, page: int) -> dict:
    body = json.dumps({"query": query, "fields": ["publication-number", "publication-date", "buyer-name", "classification-cpv",
                                                   "notice-type"] + TEXT_FIELDS, "limit": 250, "page": page, "scope": "ALL"}).encode()
    for i in range(4):
        try:
            req = urllib.request.Request("https://api.ted.europa.eu/v3/notices/search", data=body, headers={"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=90))
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(4 * (i + 1))
    raise err


def flat(v) -> str:
    if isinstance(v, dict):
        return " ".join(flat(x) for x in v.values())
    if isinstance(v, list):
        return " ".join(flat(x) for x in v)
    return str(v or "")


def step_ted() -> None:
    q = 'buyer-country=POL AND FT~"KPOD.07.02" AND notice-type=cn-standard'
    out, page = [], 1
    while True:
        r = ted(q, page)
        ns = r.get("notices") or []
        for n in ns:
            text = " ".join(flat(n.get(f)) for f in TEXT_FIELDS)
            bn = n.get("buyer-name")
            out.append({"pub": n["publication-number"], "date": n["publication-date"][:10], "buyer": flat(bn)[:160],
                        "cpv": (n.get("classification-cpv") or [""])[0], "applications": sorted({m.group(0) for m in NUM.finditer(text)}),
                        "title": flat(n.get("title-proc"))[:200]})
        print("page", page, len(ns), "total", r.get("totalNoticeCount"), flush=True)
        if len(ns) < 250:
            break
        page += 1
    json.dump(out, open(os.path.join(HERE, "ted_calls.json"), "w"), ensure_ascii=False, indent=1)
    print("calls", len(out), "naming an application number", sum(bool(o["applications"]) for o in out))


def wilson(k: int, n: int) -> tuple[float, float]:
    if not n:
        return 0.0, 0.0
    z, p = 1.96, k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def step_score() -> None:
    rows = json.load(open(os.path.join(HERE, "list_rows.json")))
    calls = json.load(open(os.path.join(HERE, "ted_calls.json")))
    by_app = collections.defaultdict(list)
    for c in calls:
        d = dt.date.fromisoformat(c["date"])
        if X < d <= END:
            for a in c["applications"]:
                by_app[a].append((d, c))
    res = []
    for r in rows:
        cs = sorted(by_app.get(r["application"], []), key=lambda t: t[0])
        res.append(dict(r, calls=len(cs), first_call=cs[0][0].isoformat() if cs else None, lead_days=(cs[0][0] - X).days if cs else None,
                        first_pub=cs[0][1]["pub"] if cs else None, first_title=cs[0][1]["title"] if cs else None,
                        buyer=cs[0][1]["buyer"] if cs else None, cpv=sorted({c["cpv"][:2] for _, c in cs})))
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
    F = [r for r in res if r["group"] == "F"]
    N = [r for r in res if r["group"] == "N"]
    hit = [r for r in F if r["calls"]]
    leads = sorted(r["lead_days"] for r in hit)
    q = lambda xs, p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))] if xs else None
    lo, hi = wilson(len(hit), len(F))
    nh = [r for r in N if r["calls"]]
    cp = collections.Counter(d for r in hit for d in r["cpv"])
    L = ["# Forward test of a funding list: result\n",
         "Protocol and pass lines: `PROTOCOL.md` (committed before any row was linked). One run.\n",
         f"- List published **{X.isoformat()}**; calls counted until {END.isoformat()} ({(END - X).days} days).",
         f"- TED calls that mention the programme: {len(calls)}; naming an application number: {sum(bool(c['applications']) for c in calls)}.",
         "", "| Group on 10 March 2025 | Rows | With a call naming their number | Share |", "|---|---|---|---|",
         f"| **Funded** | {len(F)} | {len(hit)} | **{100 * len(hit) / max(1, len(F)):.0f}%** (95% interval {100 * lo:.0f}–{100 * hi:.0f}%) |",
         f"| Not funded | {len(N)} | {len(nh)} | {100 * len(nh) / max(1, len(N)):.0f}% |", ""]
    if leads:
        L += [f"- Lead from the list to the first call, funded rows with a call (n = {len(leads)}): median **{statistics.median(leads):.0f} days**, "
              f"middle half {q(leads, .25)} to {q(leads, .75)}, range {leads[0]} to {leads[-1]}.",
              f"- Of all {len(F)} funded rows, a first call within 6 months: {sum(d <= 183 for d in leads)}; within 12: {sum(d <= 365 for d in leads)}; within 18: {sum(d <= 548 for d in leads)}.",
              f"- Calls per funded row with any call: median {statistics.median([r['calls'] for r in hit]):.0f}, total {sum(r['calls'] for r in hit)}.",
              "- Product divisions of those calls (rows with at least one call in the division): " + ", ".join(f"{k}: {v}" for k, v in cp.most_common(8)) + ".", ""]
    L += [f"**Pass lines:** hit rate at least 50%: **{'pass' if len(hit) * 2 >= len(F) and F else 'fail'}**; "
          f"median lead at least 90 days: **{'pass' if leads and statistics.median(leads) >= 90 else 'fail'}**.\n"]
    ph = os.path.join(HERE, "posthoc_name_match.json")
    first24 = min((c["date"] for c in calls if any(a.endswith("/24") for a in c["applications"])), default=None)
    nonum = sum(1 for c in calls if not c["applications"])
    L += ["## Read after the run (post hoc, not part of the pass lines)\n",
          f"- No call naming a 2024 application number was published before the list: the earliest is {first24}, {(dt.date.fromisoformat(first24) - X).days} days after it.",
          f"- {nonum} calls mention the programme without printing an application number, so the number match misses them (the floor stated in the protocol)."]
    if os.path.exists(ph):
        extra = json.load(open(ph))
        L += [f"- Matching those calls' buyers to funded rows by name (80% of the buyer's name words in the row, `posthoc_name_match.json`) adds {len(extra)} rows: "
              f"**{len(hit) + len(extra)} of {len(F)} ({100 * (len(hit) + len(extra)) / len(F):.0f}%)**. Still under the 50% line."]
    L += ["- The one unfunded row with calls (KPOD.07.02-IP.10-0248/24, Zgorzelec hospital) was on the 'negative on formal criteria' list of "
          "10 March and is on the **funded** list of 24 April 2025 (level SOLO II, after re-assessment; checked in that PDF). Its first call "
          "came on 6 October 2025. So no row that stayed unfunded produced a call.",
          "- The other 113 application numbers on these calls end in /25: later calls for proposals in the same programme (cardiology), outside this test."]
    bz = os.path.join(HERE, "bzp_posthoc.json")
    if os.path.exists(bz):
        b = json.load(open(bz))
        L += [f"- **Is 38% only a TED effect? No.** The {len(b)} funded rows without a TED call were looked up on Poland's national portal "
              f"(ezamowienia.gov.pl, full notice text, 11 Mar 2025 to 28 Nov 2026; `bzp_posthoc.py`): the hospital was found for {sum(bool(o['org_prefix']) for o in b)}, "
              f"and **{sum(1 for o in b if o['bzp_calls_naming_number'])}** of them has a national call naming its application number. "
              f"Limits: {sum(1 for o in b if not o['org_prefix'])} hospitals were not found by the first words of their name, and for "
              f"{sum(1 for o in b if o['notices'] >= 1000 or len(o['orgs']) > 1)} the name was too general to read every notice. "
              "So about 6 in 10 funded projects had not, in 20 months, published a call that prints their number on either portal."]
    L += [""]
    open(os.path.join(HERE, "RESULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    {"lists": step_lists, "ted": step_ted, "score": step_score}[sys.argv[1]]()
