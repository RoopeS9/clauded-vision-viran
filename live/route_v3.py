"""Coverage check and re-tender window for the live page, from the frozen eval_v3 rules (eval_v3/coverage.py,
eval_v3/retender_rules.py). Adds two optional route fields to buying_route.check()'s result:

  coverage: {covered: yes|possible|no, summary, systems[{scope, owner, kind, title, end, holders[], used}]}
  retender: {summary, window_start, window_end, framework, end}   (only when the buyer has its own active framework/DPS)

Furniture only: other industries get no extra fields, so a draft industry can't change anything. Nothing here changes the
route verdict, the window or the light; the page shows these as extra lines under "How they buy".
"""
from __future__ import annotations

import datetime as dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

KIND = {"DPS": "dynamic purchasing system", "FRAMEWORK": "framework"}


def _kind(k) -> str:
    return KIND.get(str(k or "").upper(), str(k or "system").lower())


def clean_holders(hs: list) -> list[str]:
    """Hilma lists holders per lot as 'A Oy (1234567-8)//B Oy (…)'; return unique names without business IDs, in order."""
    out, seen = [], set()
    for h in hs or []:
        for part in re.split(r"//|;", str(h)):
            n = re.sub(r"\s*\((?:FI)?\d{7,8}(?:-\d)?\)\s*", " ", part).strip()
            if n and n.lower() not in seen:
                seen.add(n.lower()); out.append(n)
    return out


def _names(hs: list, k: int = 4) -> str:
    hs = clean_holders(hs)
    return ", ".join(hs[:k]) + (f" and {len(hs) - k} more" if len(hs) > k else "")


def summarize(cov: dict) -> dict:
    systems = cov.get("systems") or []
    used = [s for s in systems if s.get("evidence_of_use")]
    top = (used or systems)[:1]
    if cov.get("covered") == "yes":
        s = top[0]
        summary = (f"Covered by {s['owner']}'s {_kind(s['kind'])} \"{s['title'][:80]}\", expires {s['end']}"
                   + (f"; holders {_names(s.get('holders') or [])}." if s.get("holders") else "; holders not published."))
    elif cov.get("covered") == "possible":
        # name the national system first (Hansel is open to every Finnish public buyer), then say how many exist
        s = sorted(systems, key=lambda x: ("hansel" not in str(x.get("owner", "")).lower(), x.get("end") or ""))[0]
        more = len(systems) - 1
        summary = (f"Possible: {s['owner']}'s {_kind(s['kind'])} \"{s['title'][:80]}\" (expires {s['end']})"
                   + (f" and {more} other framework{'s' if more > 1 else ''} or DPS" if more else "")
                   + " could be used, but there is no sign this buyer has used one.")
    else:
        summary = "No active framework or DPS for this product: expect the buyer's own call."
    keep = []
    for s in (used + [x for x in systems if x not in used])[:4]:
        keep.append({"scope": s.get("scope"), "owner": s.get("owner"), "kind": s.get("kind"), "title": (s.get("title") or "")[:100],
                     "expires": s.get("end"), "holders": clean_holders(s.get("holders"))[:8],
                     "used": [e if isinstance(e, str) else e.get("type") for e in (s.get("evidence_of_use") or [])][:3]})
    return {"covered": cov.get("covered"), "summary": summary, "systems": keep}


def add_terms(summary: dict, as_of: dt.date) -> dict:
    """Re-read the named framework's own notices (forecasts/club_terms.py, notices up to as_of only): add its term and option sentences
    to that system and one plain sentence to the summary. The frozen club check reads one end date and counts a call as a club."""
    systems = summary.get("systems") or []
    # only the club the summary names: with "yes" that is the first system kept (summarize() puts it first)
    s = systems[0] if systems and summary.get("covered") == "yes" else None
    if not s or s.get("kind") != "FRAMEWORK":
        return summary
    from forecasts.club_terms import club_terms
    r = club_terms(s["owner"], s["title"], as_of=as_of.isoformat())
    qs = [x for x in dict.fromkeys(sum((q["quotes"] for q in r["term_quotes"]), [])) if not re.search(r"arvo|€", x)][:2]
    src = r["term_quotes"][-1]["url"] if r["term_quotes"] else None
    s["terms"] = {"status": r["status"], "quotes": qs, "source": src, "as_of": r["checked_on"]}
    if r["status"].startswith(("re-tendering", "closed")):
        add = (f" But \"{s['title'][:60]}\" has no holders yet: its call ended with no winner"
               + (" and the new call has no award" if r["status"].startswith("re-tendering") else "") + f" (Hilma, as of {r['checked_on']}).")
    elif any(re.search(r"optio|jatkaa", x, re.I) for x in qs):
        add = f" Its notice allows extension beyond that date: \"{next(x for x in qs if re.search(r'optio|jatkaa', x, re.I))}\""
    else:
        return summary
    return dict(summary, summary=summary["summary"] + add)


def retender_for(cov: dict, buyer_id: str) -> dict | None:
    from eval_v3 import retender_rules as RT
    own = [s for s in (cov.get("systems") or []) if s.get("scope") == "own" and s.get("end")]
    if not own:
        return None
    s = sorted(own, key=lambda s: s["end"])[0]
    nid = (s.get("notice_ids") or ["?"])[0]
    w = RT.predict_window({"retender_id": f"{buyer_id}_{nid}", "buyer_id": buyer_id, "buyer_name": s.get("owner"),
                           "framework_notice": nid, "url": s.get("url"), "published": s.get("start"), "title": s.get("title") or "",
                           "kind": s.get("kind"), "start": s.get("start"), "end": s["end"], "end_basis": "notice",
                           "end_is_assumed": False, "split": "live"})
    if not w or not w.get("window_start"):
        return None
    return {"summary": f"Its own {_kind(s['kind'])} ends {s['end']}: the re-tender call is expected "
                       f"{w['window_start']} to {w['window_end']}.",
            "framework": (s.get("title") or "")[:100], "end": s["end"], "window_start": w["window_start"], "window_end": w["window_end"]}


def add_fields(route: dict, project: str, as_of: dt.date, industry: str = "furniture") -> dict:
    """Return route with `coverage` (and `retender` when it applies). Never raises: a failure is recorded as a note."""
    if industry != "furniture" or not route or not route.get("business_id"):
        return route
    try:
        from eval_v3 import coverage as C
        unit = {"unit_id": "live", "name": project, "aliases": [], "owner_ids": [route["business_id"]],
                "user_ids": list(route.get("user_ids") or []), "buyer_names": [route.get("buyer") or ""],
                "construction_notices": [], "prediction_date": as_of.isoformat()}
        cov = C.coverage_check(unit, as_of.isoformat(), "furniture")
        summ = summarize(cov)
        try:
            summ = add_terms(summ, as_of)
        except Exception as exc:  # noqa: BLE001 - keep the frozen summary without the term sentence
            summ = dict(summ, terms_note=f"term check failed: {type(exc).__name__}"[:120])
        out = dict(route, coverage=summ)
        rt = retender_for(cov, route["business_id"])
        if rt:
            out["retender"] = rt
        return out
    except Exception as exc:  # noqa: BLE001 - the page shows the route without these lines
        return dict(route, coverage_note=f"coverage check failed: {type(exc).__name__}: {exc}"[:200])


def wrap(router, project: str, industry: str = "furniture"):
    """A router that also adds coverage and re-tender fields (used by app.py and build_cache.py)."""
    def r(buyer, as_of):
        return add_fields(router(buyer, as_of), project, as_of, industry)
    return r
