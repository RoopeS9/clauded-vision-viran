#!/usr/bin/env python3
"""Buying-route check: will this buyer's furniture be an open call, or does a framework / DPS already cover it?

Reads Hilma's live eForms index (avp-read). For one buyer and one product group it looks for:
  1. the buyer's own frameworks and dynamic purchasing systems (DPS) for the product
  2. joint or central frameworks that name the buyer in their text (e.g. a regional purchasing body)
  3. the buyer's procurement plans for the product (an early 'intent' signal)
  4. how the buyer bought the product before (open calls vs. framework/DPS)
and returns a verdict with the notices behind it:
  OPEN      no framework or DPS found, and the buyer has run open calls before -> expect an open call
  DPS       a DPS covers it -> join the DPS now; it is open to new suppliers at any time
  FRAMEWORK a framework covers it -> call-off to the holders; partner with one, predict the re-tender
  UNCLEAR   nothing found either way -> ask the buyer

Several buyers can be given (the property owner and the organisation that will use the building): repeat --buyer and/or
--business-id. Evidence from all of them is merged and every item says which party it came from.

Only furniture counts (CPV 391xx or a furniture word in the title; kitchen equipment, machines, vehicle parts and museum
showcases are dropped). DPS / framework call-off award notices count as purchases, not only calls:
`furniture_purchases()` returns a buyer's furniture calls and awards in a date range, for scorers to import.

Usage:
    python buying_route.py --buyer "Ikaalisten kaupunki" --cpv 39 [--as-of 2025-08-31] [--json]
    python buying_route.py --buyer "Senaatti-kiinteistöt" --business-id 0244688-2 --as-of 2023-08-29
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
SEARCH = "https://api.hankintailmoitukset.fi/avp/eformnotices/docs/search"
FIELDS = ("id,noticeNumber,datePublished,titleFi,cpvCodes,organisationNameFi,organisationNationalRegistrationNumber,"
          "includesFrameworkAgreement,includesDynamicPurcharingSystem,isPlan,mainType,type,procedureType,"
          "winnerOrganisations,procurementDocumentsUrl,descriptionFi,isCancelled")
FRAMEWORK_YEARS = 4  # EU default maximum framework length, used when a notice states no period


def load_env() -> None:
    path = os.path.join(ROOT, ".env")
    if os.path.exists(path):
        for line in open(path):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


RETRY_STATUS = {429, 502, 503, 504}
MAX_ATTEMPTS = 7


def search(body: dict) -> list[dict]:
    """One Hilma search call. 429 and 5xx answers (and dropped connections) are retried with exponential backoff
    (2, 4, 8 ... seconds, or the server's Retry-After when it sends one)."""
    body = {"select": FIELDS, "top": 100, "count": True, **body}
    data = json.dumps(body).encode()
    for attempt in range(1, MAX_ATTEMPTS + 1):
        req = urllib.request.Request(SEARCH, data=data, method="POST", headers={
            "Ocp-Apim-Subscription-Key": os.environ["HILMA_API_KEY"], "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r).get("value", [])
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_STATUS or attempt == MAX_ATTEMPTS:
                raise
            wait = e.headers.get("Retry-After") if e.headers else None
            delay = float(wait) if wait and str(wait).replace(".", "", 1).isdigit() else 2.0 ** attempt
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == MAX_ATTEMPTS:
                raise
            delay = 2.0 ** attempt
        time.sleep(min(delay, 60))
    return []


def search_all(body: dict, pages: int = 6) -> list[dict]:
    """search() with paging (Hilma returns at most 100 rows a call)."""
    out: list[dict] = []
    for p in range(pages):
        rows = search({**body, "skip": p * 100})
        out += rows
        if len(rows) < 100:
            break
    return out


def odata(s: str) -> str:
    return s.replace("'", "''")


def norm_name(s: str) -> str:
    """Name for comparison: lowercase, hyphens read as spaces, whitespace collapsed ('Pohjois-Pohjanmaan' = 'Pohjois Pohjanmaan')."""
    return re.sub(r"[\s-]+", " ", s).strip().lower()


def word_query(word: str) -> str:
    """Full-text term for one word of a buyer name. A hyphenated word is searched as a phrase with the hyphen read as a
    space: an unquoted wildcard such as 'Pohjois-Pohjanmaan*' matches nothing in Hilma's index."""
    if "-" in word:
        return '"' + norm_name(word) + '"'
    return word + "*"


def period(n: dict) -> tuple[dt.date, dt.date, str]:
    """Best estimate of a framework/DPS period: years in the title ('2024-2028'), else published + 4 years."""
    pub = dt.date.fromisoformat(n["datePublished"][:10])
    yrs = [int(y) for y in re.findall(r"\b(20[2-4]\d)\b", n.get("titleFi") or "")]
    if len(yrs) >= 2 and max(yrs) > min(yrs):
        return dt.date(min(yrs), 1, 1), dt.date(max(yrs), 12, 31), "years in title"
    return pub, dt.date(pub.year + FRAMEWORK_YEARS, pub.month, min(pub.day, 28)), f"assumed {FRAMEWORK_YEARS} years from publication"


FURNITURE_WORDS = re.compile(r"kaluste|kalustu|kalustaminen|huonekalu|irtokalust|irtaimisto|möbler|möbel|furniture|sisustu", re.I)
# Titles that look like furniture in CPV or wording but are something else: library/self-service machines, vehicle parts,
# museum showcases and exhibitions, kitchen and clinical equipment, teaching supplies.
NOT_FURNITURE = re.compile(r"automaat|automat\b|varaosa|linja-auto|vitriin|näyttelyn|näyttelyvitr|tiedekeskus|museo|keittiölaite|"
                           r"ammattikeittiö|asiakasohjaus|hammashoito|opetustarvike|opetusväline|askartelu|tarvikkeet\b|kirjastoaineisto", re.I)
KITCHEN_CPV = "3922"          # 39220000 kitchen equipment: excluded by the supplier profile (cpv_exclude)
FURNITURE_CPV = "391"         # 39100000-39199999: furniture


def is_furniture(n: dict) -> bool:
    """True when the notice is about furniture: a furniture CPV (391xx) or a furniture word in the title, and the title
    is not one of the known look-alikes (NOT_FURNITURE). Kitchen-only CPV (3922xxxx) does not count."""
    title = n.get("titleFi") or ""
    if NOT_FURNITURE.search(title):
        return False
    codes = str(n.get("cpvCodes") or "").split()
    if codes and all(c.startswith(KITCHEN_CPV) for c in codes):
        return False
    return any(c.startswith(FURNITURE_CPV) for c in codes) or bool(FURNITURE_WORDS.search(title))


def is_product(n: dict, cpv: str) -> bool:
    """Product filter. For furniture ('39') see is_furniture(); other CPV prefixes match on the code only."""
    if cpv == "39":
        return is_furniture(n)
    return any(c.startswith(cpv) for c in str(n.get("cpvCodes") or "").split())


# Hilma's full-text syntax has no leading wildcards, so compound words are listed by their usual first parts.
FURNITURE_QUERY = ("cpvCodes:39* OR titleFi:(kaluste* OR kalustu* OR kalusta* OR huonekalu* OR irtokalust* OR irtaimisto* OR sisustu* "
                   "OR ensikalust* OR toimitilakalust* OR koulukalust* OR päiväkotikalust* OR kirjastokalust* OR möbler* OR furniture*)")


def product_query(cpv: str) -> dict:
    if cpv == "39":
        return {"search": FURNITURE_QUERY, "queryType": "full"}
    return {"search": f"{cpv}*", "searchFields": "cpvCodes", "queryType": "full"}


def has_framework_flag(n: dict) -> bool:
    return bool(n.get("includesFrameworkAgreement") or n.get("includesDynamicPurcharingSystem"))


DPS_TITLE = re.compile(r"\(DPS\)|\bDPS\b|dynaami|puitesopimus|puitejärjestely|sopimuskaudeksi", re.I)
CANCEL_TITLE = re.compile(r"^\s*(KESKEYTYS|PERUUTUS|CANCEL)", re.I)


def notice_kind(n: dict) -> str:
    """call | call_off_award | award | pin | plan | other.
    call_off_award = a contract award notice for a DPS or framework call-off (flagged by Hilma or '(DPS)' in the title)."""
    t = n.get("mainType") or ""
    if n.get("isPlan"):
        return "plan"
    if t == "PriorInformationNotices":
        return "pin"
    if t == "ContractNotices":
        return "call"
    if t == "ContractAwardNotices":
        return "call_off_award" if has_framework_flag(n) or DPS_TITLE.search(n.get("titleFi") or "") else "award"
    return "other"


def party_filter(ids: list[str]) -> str:
    return "(" + " or ".join(f"organisationNationalRegistrationNumber eq '{odata(i)}'" for i in ids) + ")"


def purchase_record(n: dict) -> dict:
    return {"notice": n.get("noticeNumber"), "id": n.get("id"), "date": (n.get("datePublished") or "")[:10], "type": n.get("mainType"),
            "kind": notice_kind(n), "title": n.get("titleFi") or "", "buyer": n.get("organisationNameFi"),
            "business_id": n.get("organisationNationalRegistrationNumber"), "cpv": n.get("cpvCodes"),
            "framework_or_dps": has_framework_flag(n) or bool(DPS_TITLE.search(n.get("titleFi") or "")),
            "description": (n.get("descriptionFi") or "")[:3000]}


def furniture_purchases(business_ids: list[str] | str, start: dt.date, end: dt.date, cpv: str = "39",
                        include_early: bool = False) -> list[dict]:
    """A buyer's furniture purchases published in [start, end]: calls for competition and contract award notices,
    including DPS / framework call-off awards. One dict per notice: notice (number), id, date, type (Hilma main type), kind
    (call | call_off_award | award; with include_early also pin | plan), title, buyer, business_id, cpv,
    framework_or_dps, description. Cancellation notices are dropped. Sorted by date."""
    ids = [business_ids] if isinstance(business_ids, str) else list(business_ids)
    if not ids:
        return []
    hits = search_all({**product_query(cpv),
                       "filter": f"{party_filter(ids)} and datePublished ge {start.isoformat()}T00:00:00Z "
                                 f"and datePublished le {end.isoformat()}T23:59:59Z",
                       "orderby": "datePublished asc"})
    keep = ("call", "call_off_award", "award") + (("pin", "plan") if include_early else ())
    out, seen = [], set()
    for n in hits:
        if not is_product(n, cpv) or CANCEL_TITLE.search(n.get("titleFi") or "") or n.get("isCancelled"):
            continue
        rec = purchase_record(n)
        if rec["kind"] not in keep or (rec["notice"], rec["id"]) in seen:
            continue
        seen.add((rec["notice"], rec["id"]))
        out.append(rec)
    return sorted(out, key=lambda r: (r["date"], r["notice"] or ""))


def brief(n: dict, party: str | None = None) -> dict:
    kind = "DPS" if n.get("includesDynamicPurcharingSystem") else "framework" if n.get("includesFrameworkAgreement") else "plan" if n.get("isPlan") else "call"
    out = {"date": n["datePublished"][:10], "kind": kind, "notice": n.get("noticeNumber"), "buyer": n.get("organisationNameFi"),
           "title": (n.get("titleFi") or "")[:120], "url": n.get("procurementDocumentsUrl"), "type": n.get("mainType")}
    if party:
        out["party"] = party
    if kind in ("DPS", "framework"):
        a, b, basis = period(n)
        out.update({"period": f"{a}..{b}", "period_basis": basis})
    if n.get("winnerOrganisations"):
        out["winners"] = n["winnerOrganisations"]
    return out


CENTRAL_BODIES = ["Hansel", "KL-Kuntahankinnat", "Kuntahankinnat", "Sarastia", "Tuomi", "Monetra", "Sansia", "Hankintakeskus"]


def central_routes(cpv: str, as_of: dt.date) -> list[dict]:
    """Frameworks and DPSs run by central or regional purchasing bodies that a municipality may be able to use.
    Whether this buyer actually uses them can't be read from Hilma: it's a question for the buyer. Furniture only."""
    names = " OR ".join(f"organisationNameFi:{b}*" for b in CENTRAL_BODIES)
    since = dt.date(as_of.year - FRAMEWORK_YEARS, as_of.month, min(as_of.day, 28)).isoformat()
    hits = search({"search": f"cpvCodes:{cpv}* AND ({names})", "queryType": "full",
                   "filter": f"(includesFrameworkAgreement eq true or includesDynamicPurcharingSystem eq true) and mainType eq 'ContractNotices' "
                             f"and datePublished ge {since}T00:00:00Z and datePublished le {as_of.isoformat()}T23:59:59Z and isCancelled eq false",
                   "orderby": "datePublished desc"})
    seen, out = set(), []
    for n in hits:
        if not is_product(n, cpv):
            continue
        key = (n.get("organisationNameFi"), re.sub(r"\W+", " ", (n.get("titleFi") or "").lower())[:40])
        if key in seen:
            continue
        seen.add(key)
        out.append(brief(n, party="central body: " + (n.get("organisationNameFi") or "?")))
    return out


def resolve_buyer(name: str) -> str:
    """Business ID (Y-tunnus) of the buyer: the most common ID among notices whose buyer name matches exactly."""
    hits = search({"search": f'"{name}"', "searchFields": "organisationNameFi", "queryType": "full", "top": 100})
    ids = [n["organisationNationalRegistrationNumber"] for n in hits
           if norm_name(n.get("organisationNameFi") or "") == norm_name(name) and n.get("organisationNationalRegistrationNumber")]
    if not ids:
        raise SystemExit(f"No Hilma notices with buyer name exactly {name!r}")
    return max(set(ids), key=ids.count)


def resolve_name(bid: str) -> str:
    """Most common buyer name on notices with this business ID (falls back to the ID itself)."""
    hits = search({"filter": f"organisationNationalRegistrationNumber eq '{odata(bid)}'", "top": 50})
    names = [n["organisationNameFi"] for n in hits if n.get("organisationNameFi")]
    return max(set(names), key=names.count) if names else bid


def make_parties(buyers: list[str] | None = None, business_ids: list[str] | None = None) -> list[dict]:
    """Parties = [{'name', 'business_id'}]: buyers given by name (ID looked up) and/or by business ID (name looked up).
    The first party is the primary buyer; the others are co-parties (e.g. property owner and user). Duplicates dropped."""
    out: list[dict] = []
    for name in buyers or []:
        out.append({"name": name, "business_id": resolve_buyer(name)})
    for bid in business_ids or []:
        if not any(p["business_id"] == bid for p in out):
            out.append({"name": resolve_name(bid), "business_id": bid})
    seen, uniq = set(), []
    for p in out:
        if p["business_id"] not in seen:
            seen.add(p["business_id"])
            uniq.append(p)
    return uniq


def check(buyer: str | list | None, cpv: str, as_of: dt.date, business_ids: list[str] | None = None,
          parties: list[dict] | None = None) -> dict:
    """Route verdict for one or several parties as of a date. `buyer` is a name or a list of names; `business_ids` adds
    parties by ID; `parties` (from make_parties) skips the lookups. Every item carries the party it came from."""
    if parties is None:
        parties = make_parties([buyer] if isinstance(buyer, str) else list(buyer or []), business_ids)
    if not parties:
        raise SystemExit("Give at least one --buyer or --business-id")
    ids = [p["business_id"] for p in parties]
    pname = {p["business_id"]: p["name"] for p in parties}
    until = f"datePublished le {as_of.isoformat()}T23:59:59Z and isCancelled eq false"
    fw = "(includesFrameworkAgreement eq true or includesDynamicPurcharingSystem eq true)"
    hist_from = dt.date(as_of.year - 3, as_of.month, min(as_of.day, 28))

    own = [n for n in search_all({**product_query(cpv), "filter": f"{party_filter(ids)} and {until}", "orderby": "datePublished desc"})
           if is_product(n, cpv) and not CANCEL_TITLE.search(n.get("titleFi") or "")]
    party_of = lambda n: pname.get(n.get("organisationNationalRegistrationNumber"), n.get("organisationNameFi"))  # noqa: E731

    # joint/central frameworks by other organisations that name any of the parties in their description
    joint, seen_j = [], set()
    for p in parties:
        town = p["name"].split()[0]
        hits = search({"search": f"{word_query(town)} AND cpvCodes:{cpv}*", "searchFields": "descriptionFi,cpvCodes", "queryType": "full",
                       "filter": f"{fw} and not {party_filter(ids)} and {until}", "orderby": "datePublished desc"})
        for n in hits:
            if is_product(n, cpv) and n.get("noticeNumber") not in seen_j:
                seen_j.add(n.get("noticeNumber"))
                joint.append((p["name"], n))

    def active(n):
        a, b, _ = period(n)
        return a <= as_of + dt.timedelta(days=365) and b >= as_of

    own_fw = [n for n in own if n.get("mainType") == "ContractNotices" and has_framework_flag(n) and active(n)]
    joint_fw = [(who, n) for who, n in joint if active(n)]
    plans = [n for n in own if n.get("isPlan")]
    calls = [n for n in own if notice_kind(n) == "call" and not has_framework_flag(n)]
    # purchases through someone else's DPS / framework: award notices of call-offs by the parties themselves
    call_offs = [n for n in own if notice_kind(n) == "call_off_award" and n["datePublished"][:10] >= hist_from.isoformat()]
    recent_calls = [n for n in calls if n["datePublished"][:10] >= hist_from.isoformat()]

    central = central_routes(cpv, as_of) if not (own_fw or joint_fw) else []
    dps_used = any(n.get("includesDynamicPurcharingSystem") or re.search(r"\(DPS\)|\bDPS\b", n.get("titleFi") or "") for n in call_offs)
    if any(n.get("includesDynamicPurcharingSystem") for n in own_fw) or any(n.get("includesDynamicPurcharingSystem") for _, n in joint_fw):
        verdict, action = "DPS", "A dynamic purchasing system covers this: join it now, it is open to new suppliers at any time."
    elif own_fw or joint_fw:
        verdict, action = "FRAMEWORK", "A framework covers this: the order goes to framework holders. Partner with one now, and predict the framework's re-tender."
    elif call_offs and len(call_offs) >= len(recent_calls):
        verdict = "DPS" if dps_used else "FRAMEWORK"
        action = (f"The buyer side bought furniture through {len(call_offs)} DPS/framework call-off(s) in the last 3 years "
                  f"against {len(recent_calls)} open call(s): expect a call-off, not a named open call. Be on the DPS/framework.")
    elif calls and not central:
        verdict, action = "OPEN", "No framework or DPS found, and the buyer has bought this with open calls before: expect an open call."
    elif calls:
        verdict, action = "OPEN", ("The buyer ran its own open calls before, but central frameworks/DPSs it could use also exist. "
                                   "Expect an open call; joining the central DPS is cheap insurance.")
    elif central:
        verdict, action = "UNCLEAR", ("No route of the buyer's own found. Central frameworks/DPSs it could use exist: "
                                      "join the open DPS as insurance and ask the buyer which route it will use.")
    else:
        verdict, action = "UNCLEAR", "Nothing found either way: ask the buyer how they plan to buy."

    return {"buyer": parties[0]["name"], "business_id": parties[0]["business_id"], "parties": parties, "cpv": cpv,
            "as_of": as_of.isoformat(), "verdict": verdict, "action": action,
            "own_frameworks_or_dps": [brief(n, party_of(n)) for n in own_fw],
            "joint_frameworks_naming_buyer": [brief(n, f"names {who}") for who, n in joint_fw][:10],
            "procurement_plans": [brief(n, party_of(n)) for n in plans][:10],
            "past_open_calls": [brief(n, party_of(n)) for n in calls][:10],
            "past_call_offs": [brief(n, party_of(n)) | {"kind": "call-off award"} for n in call_offs][:10],
            "central_routes_available": central[:10],
            "searched": {"own_notices": len(own), "joint_candidates": len(joint)}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--buyer", action="append", default=[], help="organisation name exactly as in Hilma; repeat for owner and user")
    ap.add_argument("--business-id", action="append", default=[], help="business ID (Y-tunnus); repeat for several parties")
    ap.add_argument("--cpv", default="39", help="CPV prefix of the product (39 = furniture)")
    ap.add_argument("--as-of", default=dt.date.today().isoformat(), help="only use notices published by this date (for backtests)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if not args.buyer and not args.business_id:
        ap.error("give at least one --buyer or --business-id")
    load_env()
    r = check(args.buyer, args.cpv, dt.date.fromisoformat(args.as_of), business_ids=args.business_id)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0
    print(f"{' + '.join(p['name'] for p in r['parties'])}  CPV {r['cpv']}*  as of {r['as_of']}:  {r['verdict']}\n  {r['action']}")
    for key, label in [("own_frameworks_or_dps", "own frameworks/DPS"), ("joint_frameworks_naming_buyer", "joint frameworks naming the buyer"),
                       ("procurement_plans", "procurement plans"), ("past_open_calls", "past open calls"),
                       ("past_call_offs", "past DPS/framework call-off awards"),
                       ("central_routes_available", "central routes the buyer could use")]:
        print(f"  {label}: {len(r[key])}")
        for n in r[key][:5]:
            print(f"    {n['date']} {n['kind']:9s} {n.get('period', ''):24s} {(n.get('party') or '')[:26]:26s} | {n['title'][:70]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
