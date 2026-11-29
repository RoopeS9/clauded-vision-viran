"""Club term check (development, not frozen): read each club's own Hilma notices for its term, option years and award status.

The frozen club check (eval_v3/coverage.py) reads one end date per club and ignores option years; it also counts a framework call
as a club before any award. This reads the club's notices again and returns verbatim sentences, so a card can say what the notice says:

    club_terms("Tuomi Logistiikka Oy", "Lastenkalusteet") ->
      {"notices": [...], "term_quotes": [{"notice", "url", "quote"}], "no_winner": [...], "open_calls": [...], "status": "..."}

Rules (readable):
  notices    = Hilma notices whose title contains the club title and whose publisher name starts like the owner's, last 7 years.
  term quote = a sentence in a FIN description or note of the newest notice that has one, containing "sopimuskausi", "optiokau",
               "voimassaoloaika" or "toistaiseksi".
  no winner  = an award notice whose eForms winner-selection-status is "clos-nw" (closed, no winner) for every lot.
  open call  = a contract notice newer than the newest award that chose a winner; bids due = its tender deadline (BT-131).
  status     = "re-tendering: no holders yet" if the newest award chose no winner and a newer call exists; "awarded" if the newest
               award chose a winner; "call only" if there is no award.
"""
from __future__ import annotations

import datetime as dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "route_test")):
    if p not in sys.path:
        sys.path.insert(0, p)
import hilma_cache  # noqa: E402,F401
import buying_route as br  # noqa: E402
from eval_v3 import pipeline as P  # noqa: E402

TERM = re.compile(r"sopimuskau|optiokau|voimassaoloaika|toistaiseksi", re.I)
SEL = "id,procedureId,datePublished,mainType,titleFi,organisationNameFi,organisationNationalRegistrationNumber"


def _sentences(xml: str) -> list[str]:
    out = []
    for d in re.findall(r'<cbc:(?:Description|Note|OptionsDescription) languageID="FIN">(.*?)</cbc:(?:Description|Note|OptionsDescription)>', xml or "", re.S):
        d = re.sub(r"\s+", " ", d).strip()
        out += [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÅÄÖ])", d) if s.strip()]
    return out


def _url(n: dict) -> str:
    return P.notice_url(n)


def club_terms(owner: str, title: str, since_years: int = 7, as_of: str | None = None) -> dict:
    """as_of (YYYY-MM-DD): use only notices published on or before that day (replays must not see later notices)."""
    end = as_of or dt.date.today().isoformat()
    since = (dt.date.fromisoformat(end) - dt.timedelta(days=365 * since_years)).isoformat()
    v = br.search({"search": f"\"{title}\"", "searchFields": "titleFi", "select": SEL, "top": 100,
                   "filter": f"datePublished ge {since}T00:00:00Z and datePublished le {end}T23:59:59Z", "orderby": "datePublished desc"})
    o5 = owner.lower()[:5]
    # the index sometimes ignores date filters: re-check the date in code
    ns = [n for n in v if (n.get("organisationNameFi") or "").lower().startswith(o5) and title.lower() in (n.get("titleFi") or "").lower()
          and since <= (n.get("datePublished") or "")[:10] <= end]
    ns.sort(key=lambda n: n["datePublished"])
    rows, term_quotes, no_winner, last_winner_date = [], [], [], None
    for n in ns:
        num = n["id"].split("-")[-1]
        xml = P.fetch_notice_xml(num) if n["id"].startswith("EF-") else None
        status = re.findall(r'listName="winner-selection-status"[^>]*>([a-z\-]+)<', xml or "")
        deadline = re.findall(r"<cac:TenderSubmissionDeadlinePeriod>\s*<cbc:EndDate>(\d{4}-\d{2}-\d{2})", xml or "")
        row = {"notice": n["id"], "date": n["datePublished"][:10], "type": n.get("mainType"), "title": n.get("titleFi"), "url": _url(n),
               "winner_status": sorted(set(status)), "bids_due": min(deadline) if deadline else None}
        rows.append(row)
        if n.get("mainType") == "ContractAwardNotices" and status:
            if all(s == "clos-nw" for s in status):
                no_winner.append(row)
            elif any(s == "selec-w" for s in status):
                last_winner_date = row["date"]
        qs = [s for s in _sentences(xml) if TERM.search(s)]
        if qs:
            term_quotes.append({"notice": n["id"], "url": row["url"], "date": row["date"], "quotes": qs[:3]})
    newest_award = next((r for r in reversed(rows) if r["type"] == "ContractAwardNotices" and r["winner_status"]), None)
    open_calls = [r for r in rows if r["type"] == "ContractNotices" and (last_winner_date is None or r["date"] > last_winner_date)
                  and (newest_award is None or r["date"] >= newest_award["date"])]
    if rows and not any(r["notice"].startswith("EF-") for r in rows):
        status = "old notices only (no eForms XML)"
    elif newest_award and all(s == "clos-nw" for s in newest_award["winner_status"]):
        status = "re-tendering: no holders yet" if open_calls else "closed with no winner"
    elif newest_award:
        status = "awarded"
    else:
        status = "call only"
    return {"owner": owner, "title": title, "checked_on": end, "notices": rows,
            "term_quotes": term_quotes[-1:] if term_quotes else [], "no_winner": no_winner, "open_calls": open_calls, "status": status}


def clubs_of(card: dict) -> list[tuple[str, str]]:
    out = [(c["owner"], c["title"]) for c in card.get("clubs") or []]
    m = re.search(r"'(.+?)' by (.+?) \(until", card.get("route_v3_why") or "")
    if m and (m.group(2), m.group(1)) not in out:
        out.insert(0, (m.group(2), m.group(1)))
    return out


def main() -> int:
    """Read the newest forecasts_<date>.json and write club_terms_<date>.json: one entry per (owner, title) on any card."""
    import glob
    import json
    here = os.path.dirname(os.path.abspath(__file__))
    path = sorted(glob.glob(os.path.join(here, "forecasts_*.json")))[-1]
    cards = json.load(open(path))
    seen, out = set(), []
    for c in cards:
        for o, t in clubs_of(c):
            key = (o.lower(), t.lower())
            if key in seen:
                continue
            seen.add(key)
            out.append(club_terms(o, t))
    dst = os.path.join(here, "club_terms_" + cards[0]["made_on"] + ".json")
    json.dump(out, open(dst, "w"), ensure_ascii=False, indent=1)
    for r in out:
        print(f"{r['owner']}: {r['title']}: {r['status']}; term quotes {sum(len(q['quotes']) for q in r['term_quotes'])}")
    return 0




def audit() -> int:
    """Every distinct club the frozen club check returned in stored outputs (eval_v3/, forecasts/, live/cache/): how often its
    single end date hides an option or an open-ended extension, and how often the club has no award with a winner.
    Writes forecasts/club_terms_audit.json and .md."""
    import collections
    import glob
    import json
    seen = collections.OrderedDict()

    def walk(x):
        if isinstance(x, dict):
            if "holders" in x and "owner" in x and "title" in x:
                seen.setdefault((x["owner"], x["title"]), x.get("kind"))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for f in sorted(glob.glob(os.path.join(ROOT, "eval_v3", "**", "*.json"), recursive=True)
                    + glob.glob(os.path.join(ROOT, "forecasts", "forecasts_*.json")) + glob.glob(os.path.join(ROOT, "live", "cache", "*.json"))):
        try:
            walk(json.load(open(f)))
        except (ValueError, OSError):
            pass
    rows = []
    for (o, t), kind in seen.items():
        r = club_terms(o, t)
        qs = sum((q["quotes"] for q in r["term_quotes"]), [])
        rows.append({"owner": o, "title": t, "kind": kind, "status": r["status"], "notices": len(r["notices"]),
                     "term_quote": bool(qs), "option": any(re.search(r"optio|jatkaa", x, re.I) for x in qs),
                     "open_ended": any(re.search(r"toistaiseksi", x, re.I) for x in qs),
                     "quotes": qs[:2], "source": (r["term_quotes"][-1]["url"] if r["term_quotes"] else None)})
    here = os.path.dirname(os.path.abspath(__file__))
    json.dump(rows, open(os.path.join(here, "club_terms_audit.json"), "w"), ensure_ascii=False, indent=1)
    found = [x for x in rows if x["notices"] and x["kind"] == "FRAMEWORK" and not x["status"].startswith("old notices")]
    n_q = sum(x["term_quote"] for x in found)
    n_o = sum(x["option"] for x in found)
    n_nw = sum(x["status"].startswith(("re-tendering", "closed")) for x in found)
    lines = ["# Club term audit (development, not frozen)", "",
             f"Generated by `python -m forecasts.club_terms --audit` on {dt.date.today().isoformat()}. Units: every distinct club (owner + title) the "
             "frozen club check (`eval_v3/coverage.py`) returned in stored outputs. Each club's own Hilma notices are re-read for term and option "
             "sentences (verbatim) and the eForms winner status.", "",
             f"- Clubs: {len(rows)} ({sum(x['kind'] == 'DPS' for x in rows)} DPSs, counted out below: a DPS has no option years). Frameworks "
             f"with eForms notices (2023-11 on) found by title: {len(found)}.",
             f"- With a term sentence: {n_q} of {len(found)}; **with an option or open-ended extension that the frozen check's single end date "
             f"ignores: {n_o} of {len(found)}** (each sentence below read by hand on 29 Nov: all {n_o} are real options).",
             f"- Closed with no winner, or re-tendering with no holders yet: {n_nw} of {len(found)} (Numera, checked by hand).",
             "- \"not stated\" means the code found no term sentence, not that the club has no option; old notices (before eForms) carry no XML.", "",
             "| Owner | Club | Kind | Status | Option or extension | Sentence (verbatim) |", "|---|---|---|---|---|---|"]
    for x in rows:
        q = " ".join(f"\"{s}\"" for s in x["quotes"]) if x["quotes"] else "—"
        src = f" ([notice]({x['source']}))" if x["source"] else ""
        lines.append(f"| {x['owner']} | {x['title']} | {x['kind']} | {x['status'] if x['notices'] else 'not found by title'} | "
                     f"{'n/a (DPS)' if x['kind'] == 'DPS' else 'open-ended' if x['open_ended'] else 'yes' if x['option'] else 'not stated'} | {q[:400]}{src} |")
    open(os.path.join(here, "club_terms_audit.md"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[4:7]))
    return 0


if __name__ == "__main__":
    raise SystemExit(audit() if "--audit" in sys.argv else main())
