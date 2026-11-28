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

Usage:
    python buying_route.py --buyer "Ikaalisten kaupunki" --cpv 39 [--as-of 2025-08-31] [--json]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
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


def search(body: dict) -> list[dict]:
    body = {"select": FIELDS, "top": 100, "count": True, **body}
    req = urllib.request.Request(SEARCH, data=json.dumps(body).encode(), method="POST", headers={
        "Ocp-Apim-Subscription-Key": os.environ["HILMA_API_KEY"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r).get("value", [])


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


FURNITURE_WORDS = re.compile(r"kaluste|kalustu|huonekalu|irtokalust|möbler|möbel|furniture|sisustu", re.I)


def is_product(n: dict, cpv: str) -> bool:
    """Product filter. For furniture ('39'), CPV 39 alone also catches cleaning and hygiene products,
    so keep notices with a furniture CPV (391x) or a furniture word in the title."""
    codes = str(n.get("cpvCodes") or "").split()
    if cpv != "39":
        return any(c.startswith(cpv) for c in codes)
    return any(c.startswith("391") for c in codes) or bool(FURNITURE_WORDS.search(n.get("titleFi") or ""))


def brief(n: dict) -> dict:
    kind = "DPS" if n.get("includesDynamicPurcharingSystem") else "framework" if n.get("includesFrameworkAgreement") else "plan" if n.get("isPlan") else "call"
    out = {"date": n["datePublished"][:10], "kind": kind, "notice": n.get("noticeNumber"), "buyer": n.get("organisationNameFi"),
           "title": (n.get("titleFi") or "")[:120], "url": n.get("procurementDocumentsUrl"), "type": n.get("mainType")}
    if kind in ("DPS", "framework"):
        a, b, basis = period(n)
        out.update({"period": f"{a}..{b}", "period_basis": basis})
    if n.get("winnerOrganisations"):
        out["winners"] = n["winnerOrganisations"]
    return out


CENTRAL_BODIES = ["Hansel", "KL-Kuntahankinnat", "Kuntahankinnat", "Sarastia", "Tuomi", "Monetra", "Sansia", "Hankintakeskus"]


def central_routes(cpv: str, as_of: dt.date) -> list[dict]:
    """Frameworks and DPSs run by central or regional purchasing bodies that a municipality may be able to use.
    Whether this buyer actually uses them can't be read from Hilma: it's a question for the buyer."""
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
        out.append(brief(n))
    return out


def resolve_buyer(name: str) -> str:
    """Business ID (Y-tunnus) of the buyer: the most common ID among notices whose buyer name matches exactly."""
    hits = search({"search": f'"{name}"', "searchFields": "organisationNameFi", "queryType": "full", "top": 100})
    ids = [n["organisationNationalRegistrationNumber"] for n in hits
           if norm_name(n.get("organisationNameFi") or "") == norm_name(name) and n.get("organisationNationalRegistrationNumber")]
    if not ids:
        raise SystemExit(f"No Hilma notices with buyer name exactly {name!r}")
    return max(set(ids), key=ids.count)


ACTIONS = {
    "DPS": "The buyer bought furniture through a DPS before: join that DPS before the invitation (a mini-competition gives at least 10 days to bid).",
    "FRAMEWORK": "A furniture framework covers the buyer: orders go to its holders, usually without a public notice. Partner with a holder now, and predict the framework's re-tender.",
    "OPEN": "The buyer runs its own furniture competitions: talk to it before the spec is written, then bid in the open call.",
    "UNCLEAR": "No furniture purchases by this buyer on Hilma. Most likely an open call (2 in 3 of published fit-outs); join the relevant DPS as insurance and ask the buyer.",
}


def check(buyer: str, cpv: str, as_of: dt.date, user_ids: list[str] | None = None) -> dict:
    """Route verdict for a building's furniture. The verdict is route v2 (route_test/PROTOCOL.md, frozen in 00aca4c):
    the buyer's own active furniture DPS/framework, else the route of its most recent furniture purchase (DPS call-offs
    included), else its own past calls. user_ids: business IDs of the organisations that will use the building and may
    buy for it (e.g. the hospital in a Senaatti building). The v1 lists below stay as evidence."""
    bid = resolve_buyer(buyer)
    cpv_q = {"search": f"{cpv}*", "searchFields": "cpvCodes", "queryType": "full"}
    until = f"datePublished le {as_of.isoformat()}T23:59:59Z and isCancelled eq false"
    fw = "(includesFrameworkAgreement eq true or includesDynamicPurcharingSystem eq true)"

    own = [n for n in search({**cpv_q, "filter": f"organisationNationalRegistrationNumber eq '{odata(bid)}' and {until}", "orderby": "datePublished desc"})
           if is_product(n, cpv)]
    # joint/central frameworks by other organisations that name the buyer in their description
    town = buyer.split()[0]
    joint = search({"search": f"{word_query(town)} AND cpvCodes:{cpv}*", "searchFields": "descriptionFi,cpvCodes", "queryType": "full",
                    "filter": f"{fw} and organisationNationalRegistrationNumber ne '{odata(bid)}' and {until}", "orderby": "datePublished desc"})
    joint = [n for n in joint if is_product(n, cpv)]

    def active(n):
        a, b, _ = period(n)
        return a <= as_of + dt.timedelta(days=365) and b >= as_of

    own_fw = [n for n in own if (n.get("includesFrameworkAgreement") or n.get("includesDynamicPurcharingSystem")) and active(n)]
    joint_fw = [n for n in joint if active(n)]
    plans = [n for n in own if n.get("isPlan")]
    calls = [n for n in own if not n.get("isPlan") and not (n.get("includesFrameworkAgreement") or n.get("includesDynamicPurcharingSystem"))
             and n.get("mainType") == "ContractNotices"]

    central = central_routes(cpv, as_of) if not (own_fw or joint_fw) else []
    if any(n.get("includesDynamicPurcharingSystem") for n in own_fw + joint_fw):
        verdict, action = "DPS", "A dynamic purchasing system covers this: join it now, it is open to new suppliers at any time."
    elif own_fw or joint_fw:
        verdict, action = "FRAMEWORK", "A framework covers this: the order goes to framework holders. Partner with one now, and predict the framework's re-tender."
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

    v1_verdict = verdict
    v2 = None
    if cpv == "39":
        sys.path.insert(0, os.path.join(ROOT, "route_test"))
        from route_predict import predict  # noqa: E402  (lazy: route_predict imports this module)
        v2 = predict([bid] + list(user_ids or []), as_of)
        verdict = v2["v2"]
        action = v2["why"][:1].upper() + v2["why"][1:] + ". " + ACTIONS[verdict]
        if verdict == "UNCLEAR" and central:
            action += " Central frameworks/DPSs the buyer could use: " + "; ".join(c["title"][:60] for c in central[:3]) + "."
    return {"buyer": buyer, "business_id": bid, "user_ids": list(user_ids or []), "cpv": cpv, "as_of": as_of.isoformat(),
            "verdict": verdict, "action": action, "verdict_v1": v1_verdict, "rule": "route v2" if v2 else "v1",
            "last_purchase": ([dict(v2["basis_notice"], kind=verdict)] if v2 and v2.get("basis_notice") else []),
            "own_frameworks_or_dps": [brief(n) for n in own_fw],
            "joint_frameworks_naming_buyer": [brief(n) for n in joint_fw][:10],
            "procurement_plans": [brief(n) for n in plans][:10],
            "past_open_calls": [brief(n) for n in calls][:10],
            "central_routes_available": central[:10],
            "searched": {"own_notices": len(own), "joint_candidates": len(joint)}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--buyer", required=True, help="organisation name exactly as in Hilma, e.g. 'Ikaalisten kaupunki'")
    ap.add_argument("--cpv", default="39", help="CPV prefix of the product (39 = furniture)")
    ap.add_argument("--as-of", default=dt.date.today().isoformat(), help="only use notices published by this date (for backtests)")
    ap.add_argument("--user-id", action="append", default=[], help="business ID of an organisation that will use the building and may buy for it (repeatable)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    load_env()
    r = check(args.buyer, args.cpv, dt.date.fromisoformat(args.as_of), args.user_id)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return 0
    print(f"{r['buyer']}  CPV {r['cpv']}*  as of {r['as_of']}:  {r['verdict']}\n  {r['action']}")
    for key, label in [("last_purchase", "evidence behind the verdict"), ("own_frameworks_or_dps", "own frameworks/DPS"), ("joint_frameworks_naming_buyer", "joint frameworks naming the buyer"),
                       ("procurement_plans", "procurement plans"), ("past_open_calls", "past open calls"),
                       ("central_routes_available", "central routes the buyer could use")]:
        print(f"  {label}: {len(r[key])}")
        for n in r[key][:5]:
            print(f"    {n['date']} {n['kind']:9s} {n.get('period', ''):24s} {n['buyer'][:28]:28s} | {n['title'][:80]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
