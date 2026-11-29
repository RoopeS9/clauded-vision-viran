#!/usr/bin/env python3
"""Watch list: for each funded project with a verified quote in candidates.json, has a Hilma notice named it yet?

For every project it runs Hilma full-text searches for the project's name(s) and code(s), opens each hit
(external-read/v1/notice/{id}) and keeps the hit only if the name or code is really in the notice text.
No equipment-name matching. A failed search is written as "search failed", never as "nothing".

Usage:
    python sources/fi_grants/watch.py            # search Hilma, write watch.json and WATCH.md
    python sources/fi_grants/watch.py --render   # rebuild WATCH.md from watch.json without searching
Set WATCH_CACHE=<dir> to keep fetched notices between runs.
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
import buying_route as br  # noqa: E402

TODAY = dt.date(2026, 11, 29)
SINCE = "2024-01-01"  # wider than every project's start, so a tender that came before the page is seen too
XML_URL = "https://api.hankintailmoitukset.fi/avp-eforms/external-read/v1/notice/{id}"
CACHE = os.environ.get("WATCH_CACHE")

# One row per project. `names` and `codes` are the exact strings searched and then looked for in the notice text.
# `confirm` is a regular expression per term for the in-text check (default: the term itself, case-insensitive,
# hyphen or space both accepted). page_date_kind says what kind of date page_date is.
PROJECTS = [
    {"key": "eb-fi-tampere", "candidate_index": 0, "short": "Euro-BioImaging Finland (EB-Fi), Tampere Imaging Facility",
     "names": ["Euro-BioImaging Finland", "EB-Fi", "Euro-BioImaging", "EuroBioImaging"], "codes": ["367580"]},
    {"key": "ampeeri", "candidate_index": 3, "short": "AMPEERI", "names": ["AMPEERI"], "codes": []},
    {"key": "h2go-invest", "candidate_index": 4, "short": "H2Go Invest", "names": ["H2Go Invest", "H2Go"], "codes": []},
    {"key": "syli", "candidate_index": 5, "short": "Living Biobank, cancer laboratory SYLI (investment project)",
     "names": ["SYLI", "Elävä biopankki", "Living Biobank", "Syöpälaboratorio"], "codes": [],
     "confirm": {"SYLI": r"\bSYLI\b", "__case__": True},
     "note": "Two University of Eastern Finland calls have titles that fit the list (2024-151290 'An automated pipetting system', 26 Nov 2024; "
             "2025-158829 'Identification, isolation, and enumeration of circulating tumor cells', 3 Jul 2025), but their indexed text does not name the project, so they are not counted."},
    {"key": "rikkova", "candidate_index": 7, "short": "RIKKOVA, destructive testing of batteries (investment project)",
     "names": ["RIKKOVA", "Akkujen rikkova testaus"], "codes": ["404255", "404306"],
     # 'rikkova' is also an ordinary word (destructive), so the short name counts only in capitals
     "confirm": {"RIKKOVA": r"\bRIKKOVA\b", "__case__": True}},
    {"key": "3dvetymoottorit", "candidate_index": 8, "short": "3DVetymoottorit / 3DHydrogenEngines (investment project)",
     "names": ["3DVetymoottorit", "3DHydrogenEngines", "3D vetymoottorit"], "codes": ["404299"]},
    {"key": "ahti-sampo", "candidate_index": 10, "short": "Ahti-Sampo (investment project)",
     "names": ["Ahti-Sampo"], "codes": ["408371"]},
    {"key": "filamentloop", "candidate_index": 11, "short": "FilamentLoop (investment project)",
     "names": ["FilamentLoop"], "codes": ["408353"]},
    {"key": "magics-aalto", "candidate_index": 13, "short": "MAGICS (Aalto component)", "names": ["MAGICS"], "codes": [],
     "confirm": {"MAGICS": r"\bMAGICS\b", "__case__": True}},
    {"key": "kiertobio-uef", "candidate_index": 16, "short": "KiertoBIO investment project (UEF part)",
     "names": ["KiertoBIO"], "codes": ["A81920"]},
    {"key": "kiertobio-luke", "candidate_index": 17, "short": "KiertoBIO investment project (Luke part)",
     "names": ["KiertoBIO"], "codes": ["A81921"]},
    {"key": "kiertobio-karelia", "candidate_index": 18, "short": "KiertoBIO investment project (Karelia part)",
     "names": ["KiertoBIO"], "codes": ["A81922"]},
    {"key": "xamk-geoenergia", "candidate_index": 20, "short": "Xamk: automation system around medium-depth energy wells",
     # only the full project name is searched: 'keskisyvien energiakaivojen' (medium-depth energy wells) alone is an
     # ordinary phrase and hits the Geological Survey's drilling calls for another project (Geoenergialoikka)
     "names": ["Automaatiojärjestelmällä moniuloitteisuutta keskisyvien energiakaivojen ympärille"], "codes": [],
     "note": "Weak check: this project has no short name or code, so a notice is unlikely to print it. The page plans the purchase for 2025."},
    {"key": "teknologia-kehittyy", "candidate_index": 21, "short": "Teknologia kehittyy – investoinnit (KAMK with KAO)",
     "names": ["Teknologia kehittyy"], "codes": ["A81669", "A81668", "R-02209", "405883"],
     # 'teknologia kehittyy' is also an ordinary phrase (technology develops), so it counts only with a capital T
     "confirm": {"Teknologia kehittyy": r"\bTeknologia kehittyy\b", "__case__": True},
     "note": "Joint project of KAMK and Kainuu Vocational College (KAO, part of the City of Kajaani). A81669 is KAMK's part, A81668 is KAO's part, R-02209 the group, 405883 the EURA application number printed in KAO's notice."},
]

# Page dates, read on 29 Nov 2026. "kind" says what the date is. Where a page prints no date of its own, the date is
# the publish date in the page's metadata as returned by the fetch tool, and the kind says so.
PAGE_DATES: dict[str, dict] = {
    "eb-fi-tampere": {"page_date": "2025-04-16", "page_date_kind": "launch news date, printed on the page"},
    "ampeeri": {"page_date": "2025-11-24", "page_date_kind": "decision news date, printed on the page"},
    "h2go-invest": {"page_date": "2025-10-28", "page_date_kind": "funding news date, printed on the news page",
                    "page_date_note": "University of Oulu news of 28 Oct 2025: https://www.oulu.fi/fi/uutiset/mittava-rahoitus-monitieteiselle-hankkeelle-vahapaastoiset-rekat-voidaan-tulevaisuudessa-tankata "
                                      "(the project page itself prints no date; project start 1 May 2025). No EURA code is known for this project and the notices print none, so only the name was searched."},
    "syli": {"page_date": "2024-12-16", "page_date_kind": "page publish date from page metadata",
             "page_date_note": "candidates.json gives a decision date of 19 Nov 2024; project start 1 Jan 2025."},
    "rikkova": {"page_date": "2025-03-18", "page_date_kind": "page publish date from page metadata",
                "page_date_note": "candidates.json gives a decision date of 17 May 2024, not re-checked; project start 1 Jan 2025."},
    "3dvetymoottorit": {"page_date": "2025-08-26", "page_date_kind": "page publish date from page metadata",
                        "page_date_note": "candidates.json gives a decision date of 17 May 2024, not re-checked; investment project period 1 Sep 2025 to 28 Feb 2027."},
    "ahti-sampo": {"page_date": "2026-06-03", "page_date_kind": "funding decision date (regional council meeting of 3 Jun 2026)"},
    "filamentloop": {"page_date": "2026-06-03", "page_date_kind": "funding decision date (regional council meeting of 3 Jun 2026)"},
    "magics-aalto": {"page_date": "2024-12-02", "page_date_kind": "decision news date, printed on the page"},
    "kiertobio-uef": {"page_date": "2025-10-29", "page_date_kind": "page publish date from page metadata"},
    "kiertobio-luke": {"page_date": "2026-01-21", "page_date_kind": "page publish date from page metadata",
                       "page_date_note": "The same project's UEF page was public on 29 Oct 2025."},
    "kiertobio-karelia": {"page_date": "2025-10-29", "page_date_kind": "page publish date from page metadata (UEF page, shared)"},
    "xamk-geoenergia": {"page_date": "2025-08-04", "page_date_kind": "page publish date from page metadata",
                        "page_date_note": "Project period 1 Feb 2025 to 31 Jan 2027; AKKE funding, no EURA code."},
    "teknologia-kehittyy": {"page_date": "2025-05-21", "page_date_kind": "decision news date, printed on the news page",
                            "page_date_note": "Regional Council of Kainuu news of 21 May 2025 (decided 20 May 2025): https://kainuunliitto.fi/rahoitusta-terveydenhuollon-digitaalisten-palvelujen-dataa-hyodyntavien-liikuntapalvelujen-seka-puhtaan-siirtyman-ja-kiertotalouden-osaamisen-kehittamiseen-kainuun-maakunnan-yhteistyoryhma "
                                              "KAMK's part starts 1 Sep 2025; the KAMK project page prints no date of its own."},
}


# Things read in the notice text that change how a notice should be understood.
NOTICE_NOTES = {
    "2026-054905": "award notice that says the buyer suspended this procedure; no contract",
    "2026-055289": "second call for the same device after the first was suspended",
    "2025-031466": "buyer is the co-implementer KAO (City of Kajaani); the notice quotes the EURA application 405883 'Teknologia kehittyy investoinnit'",
    "2026-039944": "award notice for the cobot welding station call",
    "2025-034720": "small purchase by KAMK; says it is part of the ERDF investment project Teknologia kehittyy (A81669)",
    "2026-046824": "advertising agency services for the project, not equipment",
}


def _get(req, tries=6):
    """HTTP with back-off on 429 and 5xx. Returns parsed JSON. Raises after the last try."""
    wait = 3
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and i < tries - 1:
                time.sleep(wait)
                wait = min(wait * 2, 40)
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            if i < tries - 1:
                time.sleep(wait)
                continue
            raise


def hilma_search(term: str) -> list[dict]:
    """Full-text search (all searchable fields) for the term as a phrase, notices published since SINCE."""
    phrase = re.sub(r"[-–]+", " ", term).replace('"', "")
    body = {"select": br.FIELDS, "top": 100, "count": True, "search": f'"{phrase}"', "queryType": "full",
            "filter": f"datePublished ge {SINCE}T00:00:00Z", "orderby": "datePublished asc"}
    req = urllib.request.Request(br.SEARCH, data=json.dumps(body).encode(), method="POST", headers={
        "Ocp-Apim-Subscription-Key": os.environ["HILMA_API_KEY"], "Content-Type": "application/json"})
    out = _get(req).get("value", [])
    time.sleep(0.7)
    return out


def notice_text(hit_id: str) -> str | None:
    """Plain text of the notice's eForms XML, or None if it cannot be opened (older-format notices)."""
    num = re.sub(r"^\D+", "", str(hit_id))
    if not num.isdigit() or not str(hit_id).startswith("EF-"):
        return None
    path = os.path.join(CACHE, f"notice_{num}.json") if CACHE else None
    if path and os.path.exists(path):
        d = json.load(open(path))
    else:
        req = urllib.request.Request(XML_URL.format(id=num), headers={"Ocp-Apim-Subscription-Key": os.environ["HILMA_API_KEY"]})
        try:
            d = _get(req)
        except Exception:  # noqa: BLE001
            return None
        time.sleep(0.5)
        if path:
            os.makedirs(CACHE, exist_ok=True)
            json.dump(d, open(path, "w"))
    if not d or not d.get("eForm"):
        return None
    xml = base64.b64decode(d["eForm"]).decode("utf-8", "replace")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", xml))


def term_re(p: dict, term: str) -> re.Pattern:
    conf = p.get("confirm", {})
    if term in conf:
        return re.compile(conf[term], 0 if conf.get("__case__") else re.I)
    pat = r"[\s\-–]*".join(re.escape(x) for x in re.split(r"[\s\-–]+", term))
    return re.compile(r"(?<![0-9A-Za-zÅÄÖåäö])" + pat + r"(?![0-9A-Za-zÅÄÖåäö])", re.I)


def check(p: dict, cand: dict) -> dict:
    page_date = dt.date.fromisoformat(p["page_date"])
    searches, found, failed = [], {}, False
    for kind, terms in (("name", p["names"]), ("code", p["codes"])):
        for term in terms:
            try:
                hits = hilma_search(term)
            except Exception as e:  # noqa: BLE001
                searches.append({"term": term, "kind": kind, "status": "search failed", "error": str(e)[:120]})
                failed = True
                continue
            confirmed = 0
            for h in hits:
                index_text = " ".join(str(h.get(k) or "") for k in ("titleFi", "descriptionFi"))
                text = notice_text(h["id"])
                opened = text is not None
                m = term_re(p, term).search(text if opened else index_text)
                if not m:
                    found.setdefault(h["id"], {"hit": h, "terms": [], "opened": opened, "context": "", "unconfirmed_term": term})
                    continue
                confirmed += 1
                src = text if opened else index_text
                rec = found.setdefault(h["id"], {"hit": h, "terms": [], "opened": opened, "context": ""})
                rec.pop("unconfirmed_term", None)
                if term not in rec["terms"]:
                    rec["terms"].append(term)
                if not rec["context"]:
                    rec["context"] = src[max(0, m.start() - 160): m.end() + 160].strip()
                if opened and not rec.get("title"):
                    rec["title"], rec["buyer"] = title_and_buyer(h["id"])
            searches.append({"term": term, "kind": kind, "status": "ok", "hits": len(hits), "hits_naming_the_term": confirmed})
    notices, unconfirmed = [], []
    for hid, rec in found.items():
        h = rec["hit"]
        pub = h["datePublished"][:10]
        row = {"hilma_id": hid, "notice_number": h.get("noticeNumber"), "published": pub, "type": h.get("mainType"),
               "title": rec.get("title") or h.get("titleFi") or "", "buyer": h.get("organisationNameFi") or rec.get("buyer") or "",
               "note": NOTICE_NOTES.get(h.get("noticeNumber"), ""),
               "notice_api_url": XML_URL.format(id=re.sub(r"^\D+", "", hid)) + " (needs the Hilma API key)" if hid.startswith("EF-") else "",
               "terms_found_in_text": rec["terms"], "notice_opened": rec["opened"], "context": rec["context"],
               "days_after_page": (dt.date.fromisoformat(pub) - page_date).days}
        if rec["terms"]:
            notices.append(row)
        else:
            row["note"] = (f"search hit for '{rec.get('unconfirmed_term')}', but the project name is not in the "
                           + ("notice text" if rec["opened"] else "indexed title or description (older-format notice, cannot be opened)")
                           + ": another use of the word, not counted")
            unconfirmed.append(row)
    notices.sort(key=lambda r: r["published"])
    if not p["names"] and not p["codes"]:
        result = "not_searched"
    elif notices:
        result = "tendered"
    elif failed:
        result = "search failed"
    else:
        result = "nothing_published_yet"
    out = {"key": p["key"], "project": p["short"], "project_name_in_candidates": cand["project_name"],
           "code": cand.get("project_code") or "", "buyer": cand["beneficiary"], "fund": cand.get("fund"),
           "page_url": p.get("page_url") or cand["source_url"], "quote": cand["quote"],
           "page_date": p["page_date"], "page_date_kind": p["page_date_kind"], "page_date_note": p.get("page_date_note", ""),
           "project_start": cand.get("start_date"), "project_end": cand.get("end_date"),
           "searched_on": TODAY.isoformat(), "searched_from": SINCE, "searches": searches,
           "result": result, "notices": notices, "hits_not_confirmed": unconfirmed, "note": p.get("note", "")}
    if failed and result == "tendered":
        out["note"] = (out["note"] + " One search failed; the list may be incomplete.").strip()
    if notices:
        calls = [n for n in notices if n["type"] != "ContractAwardNotices"] or notices
        first = calls[0]
        out["first_notice"] = {"hilma_id": first["hilma_id"], "published": first["published"], "type": first["type"],
                               "days_after_page": first["days_after_page"]}
        out["tender_first_not_a_signal"] = first["days_after_page"] < 0
    return out


_TITLE_CACHE: dict[str, tuple[str, str]] = {}


def title_and_buyer(hit_id: str) -> tuple[str, str]:
    """Procedure title and buyer name straight from the XML (the search index has no Finnish title for English notices)."""
    if hit_id in _TITLE_CACHE:
        return _TITLE_CACHE[hit_id]
    num = re.sub(r"^\D+", "", hit_id)
    path = os.path.join(CACHE, f"notice_{num}.json") if CACHE else None
    title = buyer = ""
    try:
        if path and os.path.exists(path):
            d = json.load(open(path))
        else:
            d = _get(urllib.request.Request(XML_URL.format(id=num), headers={"Ocp-Apim-Subscription-Key": os.environ["HILMA_API_KEY"]}))
        xml = base64.b64decode(d["eForm"]).decode("utf-8", "replace")
        m = re.search(r"<cac:ProcurementProject>.*?<cbc:Name[^>]*>(.*?)</cbc:Name>", xml, re.S)
        title = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
        m = re.search(r"<cac:ContractingParty>.*?<cbc:ID[^>]*>(ORG-\d+)</cbc:ID>", xml, re.S)
        if m:
            for org in re.findall(r"<efac:Company>(.*?)</efac:Company>", xml, re.S):
                if re.search(r"<cbc:ID[^>]*>" + m.group(1) + r"</cbc:ID>", org):
                    n = re.search(r"<cbc:Name[^>]*>(.*?)</cbc:Name>", org, re.S)
                    buyer = re.sub(r"\s+", " ", n.group(1)).strip() if n else ""
    except Exception:  # noqa: BLE001
        pass
    _TITLE_CACHE[hit_id] = (title, buyer)
    return title, buyer


def fmt(d: str) -> str:
    x = dt.date.fromisoformat(d)
    return f"{x.day} {x.strftime('%b %Y')}"


def render(rows: list[dict]) -> str:
    tendered = [r for r in rows if r["result"] == "tendered"]
    signal = [r for r in tendered if not r.get("tender_first_not_a_signal")]
    first_tender = [r for r in tendered if r.get("tender_first_not_a_signal")]
    open_ = [r for r in rows if r["result"] == "nothing_published_yet"]
    other = [r for r in rows if r["result"] not in ("tendered", "nothing_published_yet")]
    leads = sorted(r["first_notice"]["days_after_page"] for r in signal)
    L = ["# Grant watch list: funded projects with a public shopping list, checked against Hilma", "",
         f"Made on {fmt(TODAY.isoformat())} by `watch.py`. {len(rows)} funded projects from `candidates.json` whose quote was verified word for word on the page "
         "(BioParts is left out: it is in `BIOPARTS.md`). For each one Hilma's full text was searched for the project's name and code; "
         "every hit was opened, and it counts only if the name or code is in the notice text. No matching on equipment names.", "",
         f"- **Already tendered: {len(tendered)} of {len(rows)}** have at least one Hilma notice that names the project."
         + (f" For {len(signal)} of them the first notice came after the page date; median **{statistics.median(leads):g} days** from page to first notice (range {leads[0]} to {leads[-1]})." if leads else "")
         + (f" For {len(first_tender)} the first notice came BEFORE the page date (tender first: not a signal)." if first_tender else ""),
         f"- **Open, a watch list for suppliers: {len(open_)} of {len(rows)}** have no Hilma notice naming them as of {fmt(TODAY.isoformat())}.",
         ]
    if 0 < len(leads) < 5:
        L.append(f"- Only {len(leads)} projects have a tender, so the median is no more than the midpoint of their lead times. It is not a rate.")
    if tendered and not first_tender:
        L.append("- No project had a tender before its page date (none is marked \"tender first: not a signal\").")
    kb = [r for r in rows if r["key"].startswith("kiertobio")]
    if len(kb) > 1:
        L.append(f"- KiertoBIO is one project with {len(kb)} beneficiaries, each with its own code, and is counted as {len(kb)} rows. "
                 f"Counted once, the list is {len(rows) - len(kb) + 1} projects: {len(tendered)} tendered, {len(open_) - len(kb) + 1} open.")
    if other:
        L.append(f"- **Not decided: {len(other)}** ({'; '.join(r['project'] + ': ' + r['result'].replace('_', ' ') for r in other)}).")
    L += ["", "| Project | Buyer | Page public on | What the page says it will buy | Tenders that name the project (date, days after the page date) |",
          "|---|---|---|---|---|"]
    for r in rows:
        q = r["quote"] if len(r["quote"]) <= 190 else r["quote"][:187].rstrip() + "..."
        if r["result"] == "tendered":
            parts = []
            for n in r["notices"]:
                d = n["days_after_page"]
                when = f"{d} days after" if d >= 0 else f"{-d} days BEFORE"
                t = (n["title"] or "(no title in index)")
                t = t if len(t) <= 90 else t[:87] + "..."
                typ = {"ContractNotices": "call", "ContractAwardNotices": "award", "PriorInformationNotices": "prior notice"}.get(n["type"], n["type"])
                parts.append(f"{fmt(n['published'])}, {when}: {n['notice_number']} ({typ}, {n['buyer'] or 'buyer not in index'}) \"{t}\""
                             + (f" [{n['note']}]" if n.get("note") else ""))
            cell = "<br>".join(parts)
            if r.get("tender_first_not_a_signal"):
                cell = "**tender first: not a signal.** " + cell
        elif r["result"] == "nothing_published_yet":
            cell = f"nothing published yet as of {fmt(TODAY.isoformat())}"
        elif r["result"] == "search failed":
            cell = "search failed"
        else:
            cell = r["result"].replace("_", " ")
        if r.get("note"):
            cell += f"<br>Note: {r['note']}"
        terms = ", ".join(f"'{s['term']}'" + (" search failed" if s["status"] != "ok" else f" {s['hits_naming_the_term']}"
                          + (f" (of {s['hits']} hits)" if s["hits"] != s["hits_naming_the_term"] else "")) for s in r["searches"])
        L.append(f"| [{r['project']}]({r['page_url']})" + (f" ({r['code']})" if r["code"] else "") + f" | {r['buyer']} | {fmt(r['page_date'])} ({r['page_date_kind']}) | \"{q}\" | {cell}<br>Searched: {terms or 'nothing'} |")
    L += ["", "## How to read it", "",
          "- \"Page public on\" is the best date we have for when the purchase plan was public; the kind of date is in brackets. Days are counted from it.",
          "- \"Searched\" lists each term and how many Hilma notices really contain it (after opening each hit). Search window: notices published from "
          f"{fmt(SINCE)} to {fmt(TODAY.isoformat())}, all buyers.",
          "- A project with no notice is not a failed forecast: it is still inside its project period. It can also buy through small purchases or frameworks that never reach Hilma, or publish a call that does not print the project name.",
          "- All fields, every search and the text around each match are in `watch.json`.", ""]
    return "\n".join(L)


def main() -> None:
    out_path = os.path.join(HERE, "watch.json")
    if "--render" in sys.argv:
        rows = json.load(open(out_path))["projects"]
    else:
        br.load_env()
        cands = json.load(open(os.path.join(HERE, "candidates.json")))
        rows = []
        for p in PROJECTS:
            c = cands[p["candidate_index"]]
            p.update(PAGE_DATES.get(p["key"], {}))
            if "page_date" not in p:
                d = c.get("decision_date") or c.get("start_date")
                kind = "decision or announcement date from candidates.json" if c.get("decision_date") else "project start date"
                d = d + "-01" if len(d) == 7 else d
                p["page_date"], p["page_date_kind"] = d, kind + (" (month only, 1st used)" if len(c.get("decision_date") or c.get("start_date")) == 7 else "")
            print(p["key"], file=sys.stderr, flush=True)
            rows.append(check(p, c))
        try:  # control: a name we know is in Hilma, to show the search itself works
            control = {"term": "BioParts", "status": "ok", "hits": len(hilma_search("BioParts")), "expected": "9 notices (see BIOPARTS.md)"}
        except Exception as e:  # noqa: BLE001
            control = {"term": "BioParts", "status": "search failed", "error": str(e)[:120]}
        json.dump({"made_on": TODAY.isoformat(), "method": "Hilma full-text phrase search for each project name and code, all buyers, notices published since "
                   + SINCE + "; each hit opened (external-read/v1/notice/{id}) and counted only if the name or code is in the notice text.",
                   "limits": "The search covers the notice text held in Hilma's index (title, description and the other indexed fields), not the tender documents attached to a call. "
                             "A purchase below the publication threshold, a framework call-off, or a notice that does not print the project name is not seen.",
                   "control_search": control, "projects": rows}, open(out_path, "w"), ensure_ascii=False, indent=1)
    open(os.path.join(HERE, "WATCH.md"), "w").write(render(rows))
    for r in rows:
        print(r["key"], r["result"], [(n["notice_number"], n["published"], n["days_after_page"]) for n in r["notices"]])


if __name__ == "__main__":
    main()
