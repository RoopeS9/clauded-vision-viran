#!/usr/bin/env python3
"""A failed tender comes back (protocol: sources/failed_tender/PROTOCOL.md).

    python -m sources.failed_tender.run population   # failed sample + pool of controls
    python -m sources.failed_tender.run outcomes     # every call for tenders in the follow-up window
    python -m sources.failed_tender.run score
"""
from __future__ import annotations

import collections
import concurrent.futures as cf
import datetime as dt
import gzip
import json
import os
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
P_FROM, P_TO = dt.date(2025, 1, 1), dt.date(2025, 6, 30)
DIVS = ("30", "32", "33", "34", "38", "39", "42")
DIVQ = "main-classification-proc IN (" + " ".join(d + "*" for d in DIVS) + ")"
EEA = set("AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU LUX MLT NLD POL PRT ROU SVK SVN ESP SWE NOR ISL LIE".split())
SAMPLE, SEED, WINDOW = 1500, 29, 365
BASE = ["publication-number", "publication-date", "buyer-name", "buyer-country", "main-classification-proc", "title-proc",
        "procedure-identifier"]
RESULT = BASE + ["winner-selection-status", "non-award-justification"]


def ted(query: str, fields: list[str], page: int) -> dict:
    body = json.dumps({"query": query, "fields": fields, "limit": 250, "page": page, "scope": "ALL"}).encode()
    for i in range(6):
        try:
            req = urllib.request.Request("https://api.ted.europa.eu/v3/notices/search", data=body, headers={"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            err = RuntimeError(f"{e.code} {e.read().decode()[:300]}")
            if e.code == 400:
                raise err
            time.sleep(5 * (i + 1))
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


def names(v) -> list[str]:
    out = []
    if isinstance(v, dict):
        for x in v.values():
            out += names(x)
    elif isinstance(v, list):
        for x in v:
            out += names(x)
    elif v:
        out.append(str(v))
    return out


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s.lower(), flags=re.UNICODE).replace("_", " ")).strip()


def first(v) -> str:
    return (v[0] if isinstance(v, list) and v else v) or ""


def row(n: dict) -> dict:
    bn = names(n.get("buyer-name"))
    r = {"pub": n["publication-number"], "date": n["publication-date"][:10], "country": first(n.get("buyer-country")),
         "buyers": list(dict.fromkeys(norm(b) for b in bn)), "buyer_raw": bn[0] if bn else "",
         "cpv": first(n.get("main-classification-proc")), "title": flat(n.get("title-proc"))[:300],
         "proc": n.get("procedure-identifier") or ""}
    if "winner-selection-status" in n:
        r["status"] = n.get("winner-selection-status") or []
        r["reasons"] = n.get("non-award-justification") or []
    return r


def fetch(query: str, fields: list[str]) -> list[dict]:
    out, page = [], 1
    while True:
        ns = ted(query, fields, page).get("notices") or []
        out += [row(n) for n in ns]
        if len(ns) < 250:
            return out
        page += 1


def pubnum(p: str) -> tuple[int, int]:
    a, b = p.split("-")
    return int(b), int(a)


def eligible(r: dict) -> bool:
    return r["cpv"][:2] in DIVS and r["country"] in EEA and bool(r["buyers"]) and P_FROM <= dt.date.fromisoformat(r["date"]) <= P_TO


def step_population() -> None:
    got, d = {}, P_FROM
    while d <= P_TO:   # day by day from 1 January; stop at the end of the first day that brings the total to the sample size
        q = f"notice-type=can-standard AND winner-selection-status=clos-nw AND {DIVQ} AND publication-date={d:%Y%m%d}"
        for r in fetch(q, RESULT):
            if eligible(r) and "clos-nw" in r["status"]:
                got[r["pub"]] = r
        print(d, len(got), flush=True)
        if len(got) >= SAMPLE:
            break
        d += dt.timedelta(days=1)
    sample = sorted(got.values(), key=lambda r: pubnum(r["pub"]))[:SAMPLE]
    json.dump(sample, open(os.path.join(HERE, "population.json"), "w"), ensure_ascii=False, indent=0)
    a, b = min(r["date"] for r in sample), max(r["date"] for r in sample)
    print("failed sample", len(sample), a, b)
    pool = {}
    d = dt.date.fromisoformat(a)
    while d <= dt.date.fromisoformat(b):
        for r in fetch(f"notice-type=can-standard AND {DIVQ} AND publication-date={d:%Y%m%d}", RESULT):
            if eligible(r) and r.get("status") and all(s == "selec-w" for s in r["status"]):
                pool[r["pub"]] = r
        print("pool", d, len(pool), flush=True)
        d += dt.timedelta(days=1)
    json.dump(sorted(pool.values(), key=lambda r: pubnum(r["pub"])), gzip.open(os.path.join(HERE, "controls_pool.json.gz"), "wt"), ensure_ascii=False)


def step_outcomes() -> None:
    sample = json.load(open(os.path.join(HERE, "population.json")))
    a = dt.date.fromisoformat(min(r["date"] for r in sample)) + dt.timedelta(days=1)
    b = dt.date.fromisoformat(max(r["date"] for r in sample)) + dt.timedelta(days=WINDOW)
    slices, d = [], a
    while d <= b:
        e = min(d + dt.timedelta(days=6), b)
        slices.append((d, e))
        d = e + dt.timedelta(days=1)

    def one(s):
        r = fetch(f"notice-type=cn-standard AND {DIVQ} AND publication-date>={s[0]:%Y%m%d} AND publication-date<={s[1]:%Y%m%d}", BASE)
        print(s[0], len(r), flush=True)
        return r
    calls = {}
    with cf.ThreadPoolExecutor(4) as ex:
        for rs in ex.map(one, slices):
            for r in rs:
                if r["cpv"][:2] in DIVS:
                    calls[r["pub"]] = r
    # the full set (about 114,000 calls, 15 MB) is too big for git: keep only calls whose buyer + 5-digit code equals that of
    # a notice in the failed sample or in the pool of controls. Nothing else can ever match, so the score is unchanged.
    pool = json.load(gzip.open(os.path.join(HERE, "controls_pool.json.gz"), "rt"))
    keys = {(r["buyers"][0], r["cpv"][:5]) for r in sample} | {(r["buyers"][0], r["cpv"][:5]) for r in pool}
    kept = [c for c in sorted(calls.values(), key=lambda r: pubnum(r["pub"])) if any((b, c["cpv"][:5]) in keys for b in c["buyers"])]
    json.dump({"from": a.isoformat(), "to": b.isoformat(), "calls_fetched": len(calls), "calls": kept},
              gzip.open(os.path.join(HERE, "calls.json.gz"), "wt"), ensure_ascii=False)
    print("calls fetched", len(calls), "kept", len(kept), a, b)


def words(title: str) -> set[str]:
    return {w for w in norm(title).split() if len(w) >= 6 and w.isalpha()}


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.1f}%" if b else "n/a"


def step_score() -> None:
    sample = json.load(open(os.path.join(HERE, "population.json")))
    pool = json.load(gzip.open(os.path.join(HERE, "controls_pool.json.gz"), "rt"))
    cj = json.load(gzip.open(os.path.join(HERE, "calls.json.gz"), "rt"))
    index = collections.defaultdict(list)
    for c in cj["calls"]:
        for b in c["buyers"]:
            index[(b, c["cpv"][:5])].append(c)

    def follow(u: dict) -> dict | None:
        x = dt.date.fromisoformat(u["date"])
        best = None
        for c in index.get((u["buyers"][0], u["cpv"][:5]), []):
            y = dt.date.fromisoformat(c["date"])
            if x < y <= x + dt.timedelta(days=WINDOW) and c["proc"] != u["proc"]:
                if best is None or (c["date"], pubnum(c["pub"])) < (best["date"], pubnum(best["pub"])):
                    best = c
        return best

    units, seen = [], set()
    for r in sorted(sample, key=lambda r: pubnum(r["pub"])):
        k = (r["buyers"][0], r["cpv"][:5], r["date"])
        if k not in seen:
            seen.add(k)
            units.append(r)
    failed_keys = {(u["buyers"][0], u["cpv"][:5]) for u in units}
    rng = random.Random(SEED)
    by = collections.defaultdict(list)
    for p in pool:
        if (p["buyers"][0], p["cpv"][:5]) not in failed_keys:
            by[(p["country"], p["cpv"][:2])].append(p)
    rows = []
    for u in sorted(units, key=lambda r: (r["date"], pubnum(r["pub"]))):
        lst = by[(u["country"], u["cpv"][:2])]
        ctl = lst.pop(rng.randrange(len(lst))) if lst else None
        fu, fc = follow(u), follow(ctl) if ctl else None
        rows.append({"unit": u, "next": fu, "days": (dt.date.fromisoformat(fu["date"]) - dt.date.fromisoformat(u["date"])).days if fu else None,
                     "control": ctl, "control_next": fc})

    n = len(rows)
    f = sum(1 for r in rows if r["next"])
    withc = [r for r in rows if r["control"]]
    nc, fc_ = len(withc), sum(1 for r in withc if r["control_next"])
    fw = sum(1 for r in withc if r["next"])
    days = sorted(r["days"] for r in rows if r["next"])
    q = statistics.quantiles(days, n=4) if len(days) >= 4 else [None] * 3
    share_f, share_c = f / n, (fc_ / nc if nc else 0)
    out = {"sample_notices": len(sample), "sample_dates": [min(r["date"] for r in sample), max(r["date"] for r in sample)],
           "units": n, "followed": f, "share_failed": share_f, "controls": nc, "controls_followed": fc_, "share_control": share_c,
           "failed_followed_among_units_with_control": fw, "units_without_control": n - nc,
           "ratio": share_f / share_c if share_c else None, "days_median": statistics.median(days) if days else None,
           "days_q1": q[0], "days_q3": q[2], "calls_window": [cj["from"], cj["to"]], "calls_fetched": cj.get("calls_fetched"), "calls_kept": len(cj["calls"]),
           "pass_30pct": share_f >= 0.30, "pass_1_5x": bool(share_c) and share_f >= 1.5 * share_c}
    print(json.dumps(out, indent=1))
    print("\n| | units | followed by a new tender within 365 days | share |\n|---|---|---|---|")
    print(f"| closed with no winner | {n} | {f} | {pct(f, n)} |")
    print(f"| control (a winner was chosen) | {nc} | {fc_} | {pct(fc_, nc)} |")
    print(f"| closed with no winner, only units that got a control | {nc} | {fw} | {pct(fw, nc)} |")

    print("\n| country | failed units | came back | share | controls | controls followed | share |\n|---|---|---|---|---|---|---|")
    cc = collections.Counter(r["unit"]["country"] for r in rows)
    country = {}
    for c, k in cc.most_common():
        if k >= 20:
            a = sum(1 for r in rows if r["unit"]["country"] == c and r["next"])
            wc = [r for r in rows if r["unit"]["country"] == c and r["control"]]
            b = sum(1 for r in wc if r["control_next"])
            country[c] = [k, a, len(wc), b]
            print(f"| {c} | {k} | {a} | {pct(a, k)} | {len(wc)} | {b} | {pct(b, len(wc))} |")
    out["by_country"] = country

    # after-the-fact splits, NOT part of the pass lines
    print("\nafter the fact (not part of the test):")
    extra = {}
    for label, test in [("every lot closed with no winner", lambda u: all(s == "clos-nw" for s in u["status"])),
                        ("only some lots closed with no winner", lambda u: not all(s == "clos-nw" for s in u["status"]))]:
        g = [r for r in rows if test(r["unit"])]
        a = sum(1 for r in g if r["next"])
        gc = [r for r in g if r["control"]]
        b = sum(1 for r in gc if r["control_next"])
        extra[label] = [len(g), a, len(gc), b]
        print(f"  {label}: {a}/{len(g)} = {pct(a, len(g))}; their controls {b}/{len(gc)} = {pct(b, len(gc))}")
    for dv in DIVS:
        g = [r for r in rows if r["unit"]["cpv"][:2] == dv]
        gc = [r for r in g if r["control"]]
        a, b = sum(1 for r in g if r["next"]), sum(1 for r in gc if r["control_next"])
        extra["division " + dv] = [len(g), a, len(gc), b]
        print(f"  product division {dv}: {a}/{len(g)} = {pct(a, len(g))}; their controls {b}/{len(gc)} = {pct(b, len(gc))}")
    g = [r for r in rows if r["unit"]["cpv"][:2] != "33"]
    gc = [r for r in g if r["control"]]
    a, b = sum(1 for r in g if r["next"]), sum(1 for r in gc if r["control_next"])
    extra["all divisions except 33"] = [len(g), a, len(gc), b]
    print(f"  everything except division 33 (medical): {a}/{len(g)} = {pct(a, len(g))}; their controls {b}/{len(gc)} = {pct(b, len(gc))}")
    for lo, hi in [(1, 30), (31, 90), (91, 180), (181, 365)]:
        a = sum(1 for r in rows if r["next"] and lo <= r["days"] <= hi)
        b = sum(1 for r in withc if r["control_next"] and lo <= (dt.date.fromisoformat(r["control_next"]["date"]) - dt.date.fromisoformat(r["control"]["date"])).days <= hi)
        extra[f"first new tender in days {lo}-{hi}"] = [a, n, b, nc]
        print(f"  first new tender in days {lo}-{hi}: failed {a}/{n} = {pct(a, n)}; control {b}/{nc} = {pct(b, nc)}")
    reasons = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        for why in set(r["unit"]["reasons"]) or {"(none given)"}:
            reasons[why][0] += 1
            reasons[why][1] += bool(r["next"])
    for why, (k, a) in sorted(reasons.items(), key=lambda kv: -kv[1][0]):
        print(f"  reason {why}: {a}/{k} = {pct(a, k)}")
    extra["by_reason"] = reasons
    top = collections.Counter(w for u in sample for w in words(u["title"]))
    common = {w for w, _ in top.most_common(30)}

    def shared(a: str, b: str) -> list[str]:
        return sorted((words(a) & words(b)) - common)
    sf = sum(1 for r in rows if r["next"] and shared(r["unit"]["title"], r["next"]["title"]))
    sc = sum(1 for r in withc if r["control_next"] and shared(r["control"]["title"], r["control_next"]["title"]))
    extra["followed_and_titles_share_a_distinctive_word"] = {"failed": [sf, n], "control": [sc, nc]}
    print(f"  followed AND titles share a distinctive word: failed {sf}/{n} = {pct(sf, n)}; control {sc}/{nc} = {pct(sc, nc)}")
    out["after_the_fact"] = extra

    # examples: fixed rule from the protocol
    ex, buyers = [], set()
    for r in sorted((r for r in rows if r["next"]), key=lambda r: (r["unit"]["date"], pubnum(r["unit"]["pub"]))):
        sh = shared(r["unit"]["title"], r["next"]["title"])
        if sh and r["unit"]["buyers"][0] not in buyers:
            buyers.add(r["unit"]["buyers"][0])
            ex.append({"x": r["unit"]["date"], "buyer": r["unit"]["buyer_raw"], "country": r["unit"]["country"], "title_x": r["unit"]["title"],
                       "pub_x": r["unit"]["pub"], "y": r["next"]["date"], "title_y": r["next"]["title"], "pub_y": r["next"]["pub"],
                       "days": r["days"], "shared": sh, "lots": len(r["unit"]["status"]),
                       "lots_no_winner": sum(1 for s in r["unit"]["status"] if s == "clos-nw"), "reasons": sorted(set(r["unit"]["reasons"]))})
        if len(ex) == 8:
            break
    out["examples"] = ex
    out["common_words_excluded"] = sorted(common)
    print()
    for e in ex:
        print(f"saw: {e['x']}, {e['buyer']}, {e['country']}, tender for {e['title_x']} closed with no winner ({e['pub_x']}) → happened: {e['y']}, "
              f"new tender {e['title_y']} ({e['pub_y']}), {e['days']} days later   [lots {e['lots_no_winner']}/{e['lots']} no winner; shared {e['shared']}]")
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), ensure_ascii=False, indent=1)
    json.dump([{"pub_x": r["unit"]["pub"], "x": r["unit"]["date"], "country": r["unit"]["country"], "buyer": r["unit"]["buyer_raw"],
                "cpv5": r["unit"]["cpv"][:5], "pub_y": r["next"]["pub"] if r["next"] else None, "y": r["next"]["date"] if r["next"] else None,
                "days": r["days"], "control_pub": r["control"]["pub"] if r["control"] else None,
                "control_next_pub": r["control_next"]["pub"] if r["control_next"] else None} for r in rows],
              open(os.path.join(HERE, "pairs.json"), "w"), ensure_ascii=False, indent=0)


if __name__ == "__main__":
    {"population": step_population, "outcomes": step_outcomes, "score": step_score}[sys.argv[1]]()
