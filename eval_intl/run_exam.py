"""The one exam run. Usage: python -m eval_intl.run_exam --frozen <40-hex freeze commit> [--resume]

Refuses unless
  - <commit> is a full hash of a commit in this repository,
  - the rule files (ted.py, build.py, calibrate.py, windows.json, PROTOCOL.md) are byte-identical to that commit,
  - audit_cache passes (no exam-country equipment request on disk before the run),
  - the exam has not been run before (eval_intl/exam_run.json; --resume only continues a run that crashed before
    writing results, from the same cache).
Then fetches EXAM-country outcomes through the guarded path (freeze_commit passed to ted.py), applies the frozen
matcher, and computes the protocol metrics for health (and lab only if windows.json says it is powered).
Writes eval_intl/exam_results.json and eval_intl/RESULTS.md.
"""
import argparse, datetime as dt, json, math, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RULE_FILES = ["eval_intl/ted.py", "eval_intl/build.py", "eval_intl/calibrate.py", "eval_intl/windows.json",
              "eval_intl/PROTOCOL.md"]
MARKER = os.path.join(HERE, "exam_run.json")
RESULTS_JSON = os.path.join(HERE, "exam_results.json")
RESULTS_MD = os.path.join(HERE, "RESULTS.md")


class Refused(SystemExit):
    pass


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True)


def check_commit(commit):
    if not re.fullmatch(r"[0-9a-f]{40}", commit or ""):
        raise Refused("refused: --frozen must be a full 40-character commit hash")
    if git("cat-file", "-e", f"{commit}^{{commit}}").returncode != 0:
        raise Refused(f"refused: {commit} is not a commit in this repository")


def check_rule_files(commit, read_commit_file=None, read_work_file=None):
    read_commit_file = read_commit_file or (lambda p: git("show", f"{commit}:{p}"))
    read_work_file = read_work_file or (lambda p: open(os.path.join(ROOT, p), "rb").read())
    bad = []
    for p in RULE_FILES:
        r = read_commit_file(p)
        frozen = r.stdout if hasattr(r, "stdout") else r
        ok = (r.returncode == 0) if hasattr(r, "returncode") else frozen is not None
        try:
            work = read_work_file(p)
        except OSError:
            work = None
        if not ok or work is None or frozen != work:
            bad.append(p)
    if bad:
        raise Refused(f"refused: rule files differ from the frozen commit or are missing: {bad}")


def check_not_run(marker=MARKER, resume=False):
    if os.path.exists(RESULTS_JSON if marker == MARKER else marker + ".results"):
        raise Refused("refused: the exam has already been run (results exist)")
    if os.path.exists(marker):
        m = json.load(open(marker))
        if not (resume and m.get("status") == "started"):
            raise Refused(f"refused: the exam has already been run ({m.get('status')} at {m.get('started')})")
        return m
    if resume:
        raise Refused("refused: --resume without a started run")
    return None


def check_audit():
    from eval_intl import audit_cache
    rows, bad, info = audit_cache.audit()
    if bad:
        raise Refused(f"refused: cache audit fails ({len(bad)} exam-country equipment requests)")
    return {"requests": len(rows), "bad": 0}


def check_powered(windows):
    """PROTOCOL: the exam runs only if expected named calls >= 30 (health is the primary family)."""
    h = windows["families"].get("health", {})
    if not h.get("powered"):
        raise Refused(f"refused: not powered (health expected exam named calls {h.get('expected_exam_named_calls')} < 30)")


def wilson(k, n, z=1.96):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]


def share(k, n):
    return {"k": k, "n": n, "share": round(k / n, 3) if n else None, "wilson95": wilson(k, n)}


def inside(lag, w):
    return w is not None and w[0] <= lag <= w[1]


def metrics(anchors, outcomes, fw, cap, field="named_readable"):
    """fw = windows.json family block. Returns the protocol metrics for one family."""
    from eval_intl.build import add_months, pdate
    W, W50 = fw["W_effective"], [max(fw["W50"][0], -12.0), min(fw["W50"][1], 72.0)]
    plc, plc50 = fw["placebo_effective"], fw["placebo_W50_effective"]
    ids = {a["anchor_id"] for a in anchors}
    named = [o for o in outcomes if o["anchor_id"] in ids and o.get(field) and -12 <= o["lag_months"] <= 72]
    allc = [o for o in outcomes if o["anchor_id"] in ids and -12 <= o["lag_months"] <= 72]
    capd = pdate(cap)
    elig = [a for a in anchors if add_months(pdate(a["published"]), math.ceil(W[1])) <= capd]
    eids = {a["anchor_id"] for a in elig}

    def call_level(calls, w, p):
        return {"W": share(sum(inside(o["lag_months"], w) for o in calls), len(calls)),
                **{f"placebo_{k}": share(sum(inside(o["lag_months"], v) for o in calls), len(calls)) for k, v in p.items()}}

    def anchor_level(calls, w, p):
        def cnt(win):
            hit = {o["anchor_id"] for o in calls if o["anchor_id"] in eids and inside(o["lag_months"], win)}
            return share(len(hit), len(eids))
        return {"W": cnt(w), **{f"placebo_{k}": cnt(v) for k, v in p.items()}}

    res = {"windows": {"W": W, "W50": W50, "placebo": plc, "placebo_W50": plc50},
           "anchors": len(anchors), "anchors_eligible_for_anchor_level": len(elig),
           "m1_named_calls_in_W": call_level(named, W, plc),
           "m2_anchors_with_named_call_in_W": anchor_level(named, W, plc),
           "m3_W50": {"calls": call_level(named, W50, plc50), "anchors": anchor_level(named, W50, plc50)},
           "secondary_buyer_calls_in_W": call_level(allc, W, plc)}
    m1 = res["m1_named_calls_in_W"]
    pl = max(m1["placebo_minus24"]["share"] or 0, m1["placebo_plus24"]["share"] or 0)
    s = m1["W"]["share"]
    res["criterion1"] = bool(s is not None and s >= 0.5 and s >= 1.5 * pl)
    per = {}
    for c in sorted({a["country"] for a in anchors}):
        ca = [a for a in anchors if a["country"] == c]
        cids = {a["anchor_id"] for a in ca}
        cn = [o for o in named if o["anchor_id"] in cids]
        cl = call_level(cn, W, plc)
        cpl = max(cl["placebo_minus24"]["share"] or 0, cl["placebo_plus24"]["share"] or 0)
        cs = cl["W"]["share"]
        per[c] = {"anchors": len(ca), "named_calls": len(cn), "calls": cl,
                  "holds": bool(cs is not None and cs >= 0.5 and cs >= 1.5 * cpl) if len(cn) >= 5 else None}
    res["m4_per_country"] = per
    judged = [v for v in per.values() if v["holds"] is not None]
    res["criterion2"] = bool(judged) and sum(v["holds"] for v in judged) >= len(judged) / 2
    res["countries_with_5_named"] = len(judged)
    res["pass"] = res["criterion1"] and res["criterion2"]
    return res


def explain(a, calls, fw, field="named_readable", token_field="matched_token_readable"):
    from eval_intl.build import add_months, pdate
    W = fw["W_effective"]
    d = pdate(a["published"])
    w0, w1 = add_months(d, math.floor(W[0])), add_months(d, math.ceil(W[1]))
    nm = [o for o in calls if o.get(field)]
    k = sum(inside(o["lag_months"], W) for o in nm)
    toks = sorted({o.get(token_field) or "" for o in nm} - {""})
    ids = ", ".join(o["publication_number"] for o in nm[:8]) + (" ..." if len(nm) > 8 else "")
    tok = "', '".join(toks[:4])
    return (f"{a['buyer_name']}, {a['country']}: construction awarded {a['published']} (TED {a['publication_number']}). "
            f"Rule: equipment calls {W[0]:g}–{W[1]:g} months later → window {w0}–{w1}. "
            f"Happened: {len(nm)} calls naming '{tok}' (TED {ids or '-'}), {k} inside.")


def write_results(res, started, commit):
    with open(RESULTS_JSON, "w") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    L = []
    for fam, r in res["families"].items():
        if r.get("not_run"):
            L.append(f"- {fam}: not run ({r['not_run']}).")
            continue
        m1, m2 = r["m1_named_calls_in_W"], r["m2_anchors_with_named_call_in_W"]
        L.append(f"- {fam}: {m1['W']['k']}/{m1['W']['n']} exam strict-named calls inside W={r['windows']['W']} "
                 f"({m1['W']['share']}, 95% {m1['W']['wilson95']}) vs placebo -24 {m1['placebo_minus24']['share']} / "
                 f"+24 {m1['placebo_plus24']['share']}; anchors with a named call in W {m2['W']['k']}/{m2['W']['n']} "
                 f"vs placebo {m2['placebo_minus24']['k']}/{m2['placebo_plus24']['k']}; "
                 f"criterion 1 {'PASS' if r['criterion1'] else 'FAIL'}, criterion 2 {'PASS' if r['criterion2'] else 'FAIL'} "
                 f"({r['countries_with_5_named']} countries with >= 5 named calls) => {'PASS' if r['pass'] else 'FAIL'}.")
    head = [f"# eval_intl exam results", "", f"Frozen commit {commit}; run started {started}. One run.", ""]
    summary = (L + ["- Truth = TED contract notices (CPV 331* excl. 3314* / 38* excl. 381*, 382*) of the same buyer, "
                    "named by the frozen strict matcher; windows from practice countries only (windows.json).",
                    "- Details per country and per anchor below; failures kept."])[:5]
    body = ["", "## Per exam country (health)", ""]
    for fam, r in res["families"].items():
        if r.get("not_run"):
            continue
        body.append(f"### {fam}")
        for c, v in r["m4_per_country"].items():
            cl = v["calls"]
            body.append(f"- {c}: anchors {v['anchors']}, named calls {v['named_calls']}, in W {cl['W']['k']} "
                        f"({cl['W']['share']}, {cl['W']['wilson95']}), placebo -24 {cl['placebo_minus24']['k']}, "
                        f"+24 {cl['placebo_plus24']['k']}, holds {v['holds']}")
        body += ["", f"#### Per anchor ({fam})", ""] + [f"- {x}" for x in r["explanations"]] + [""]
    with open(RESULTS_MD, "w") as f:
        f.write("\n".join(head + summary + body) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--frozen", required=True)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args(argv)
    check_commit(args.frozen)
    check_rule_files(args.frozen)
    prev = check_not_run(resume=args.resume)
    windows = json.load(open(os.path.join(HERE, "windows.json")))
    check_powered(windows)
    audit = check_audit()
    started = (prev or {}).get("started") or dt.datetime.now(dt.timezone.utc).isoformat()
    with open(MARKER, "w") as f:
        json.dump({"status": "started", "started": started, "frozen": args.frozen, "audit_before": audit,
                   "resumed": bool(prev)}, f)
    from eval_intl import build
    anchors = json.load(open(os.path.join(HERE, "anchors.json")))
    field, tokf = windows.get("match_field", "named_readable"), windows.get("token_field", "matched_token_readable")
    pass1 = build.step_fetch_outcomes(anchors, split="exam", freeze_commit=args.frozen)
    outcomes, stats = build.step_outcomes(anchors, pass1, split="exam", freeze_commit=args.frozen,
                                          out_name="outcomes_exam.json")
    res = {"frozen": args.frozen, "started": started, "fetch_stats": dict(stats), "families": {}}
    exam = [a for a in anchors if a["split"] == "exam"]
    for fam in ("health", "lab"):
        fw = windows["families"].get(fam, {})
        if not fw.get("powered"):
            res["families"][fam] = {"not_run": f"practice power {fw.get('expected_exam_named_calls')} < 30"}
            continue
        fa = [a for a in exam if a["family"] == fam]
        r = metrics(fa, outcomes, fw, windows["cap"], field)
        by = {}
        for o in outcomes:
            by.setdefault(o["anchor_id"], []).append(o)
        r["explanations"] = [explain(a, by.get(a["anchor_id"], []), fw, field, tokf) for a in fa]
        res["families"][fam] = r
    write_results(res, started, args.frozen)
    with open(MARKER, "w") as f:
        json.dump({"status": "done", "started": started, "finished": dt.datetime.now(dt.timezone.utc).isoformat(),
                   "frozen": args.frozen, "audit_before": audit, "resumed": bool(prev)}, f)
    print(open(RESULTS_MD).read()[:2000])


if __name__ == "__main__":
    main()
