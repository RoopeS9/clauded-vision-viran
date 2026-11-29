"""List every cached TED request and fail if any equipment (CPV 33*/38*) query or XML fetch concerns an exam country.

Usage: python -m eval_intl.audit_cache [--list FILE]
Exit code 0 = clean, 1 = an equipment request touched an exam country (or was not restricted to practice countries).
"""
import glob, json, os, re, sys

from eval_intl import ted


def audit(cache=ted.CACHE):
    rows, bad, info = [], [], {"anchor_responses_with_exam_notice_having_33_38_cpv": 0}
    post_freeze = info["post_freeze_exam_requests"] = []
    for p in sorted(glob.glob(os.path.join(cache, "search", "*.json"))):
        with open(p) as f:
            d = json.load(f)
        q = d["request"]["query"]
        eq = ted.equipment_cpvs(q)
        countries = ted.positive_countries(q)
        purpose = (d.get("meta") or {}).get("purpose", "")
        line = f"search\t{purpose}\tpage={d['request'].get('page')}\t{d.get('url')}\t{q}"
        rows.append(line)
        notices = (d.get("response") or {}).get("notices") or []
        fc = (d.get("meta") or {}).get("freeze_commit")
        if eq and fc and re.fullmatch(r"[0-9a-f]{40}", str(fc)):
            post_freeze.append(line)       # made by run_exam.py with the freeze commit: listed, not a violation
            continue
        if eq:
            reason = None
            if not countries:
                reason = "equipment query without buyer-country restriction"
            elif set(countries) & ted.EXAM:
                reason = f"equipment query for exam countries {sorted(set(countries) & ted.EXAM)}"
            elif ted.EXCLUDE_EXAM not in q:
                info["equipment_queries_without_exam_exclusion"] = info.get("equipment_queries_without_exam_exclusion", 0) + 1
            # belt and braces: no exam-country notice may be in an equipment response
            hits = [n.get("publication-number") for n in notices if set(n.get("buyer-country") or []) & ted.EXAM]
            if hits:
                reason = (reason or "") + f" response holds exam-country notices {hits[:5]}"
            if reason:
                bad.append(f"{os.path.basename(p)}: {reason}: {q}")
        else:
            for n in notices:
                if set(n.get("buyer-country") or []) & ted.EXAM and \
                        any(c.startswith(("33", "38")) for c in (n.get("classification-cpv") or [])):
                    info["anchor_responses_with_exam_notice_having_33_38_cpv"] += 1
    for p in sorted(glob.glob(os.path.join(cache, "xml", "*.meta.json"))):
        with open(p) as f:
            d = json.load(f)
        meta = d.get("meta") or {}
        rows.append(f"xml\t{meta.get('purpose', '')}\t{meta.get('country', '')}\t{d.get('url')}")
        if meta.get("purpose") == "outcome" and meta.get("country") not in ted.PRACTICE:
            bad.append(f"{os.path.basename(p)}: outcome XML for {meta.get('country')}")
    return rows, bad, info


def main(argv):
    rows, bad, info = audit()
    out = None
    if "--list" in argv:
        out = argv[argv.index("--list") + 1]
        with open(out, "w") as f:
            f.write("\n".join(rows) + "\n")
    n_search = sum(r.startswith("search") for r in rows)
    n_equip = sum(1 for r in rows if r.startswith("search") and ted.equipment_cpvs(r.split("\t", 4)[-1]))
    n_xml = sum(r.startswith("xml") for r in rows)
    print(f"cached requests: {len(rows)} (search pages {n_search}, of which equipment queries {n_equip}; xml {n_xml})")
    print(f"exam countries: {' '.join(sorted(ted.EXAM))}")
    print(f"construction-anchor responses holding an exam-country award notice with an additional 33*/38* CPV: "
          f"{info['anchor_responses_with_exam_notice_having_33_38_cpv']} (anchor notices, not outcomes)")
    if out:
        print(f"full request list: {out}")
    print(f"post-freeze requests made by run_exam.py with the freeze commit: {len(info['post_freeze_exam_requests'])}")
    if bad:
        print(f"FAIL: {len(bad)} equipment requests concern exam countries")
        for b in bad[:50]:
            print("  " + b)
        return 1
    print("PASS: no equipment (33*/38*) query or XML fetch concerns an exam country")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
