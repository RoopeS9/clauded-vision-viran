#!/usr/bin/env python3
"""Route predictor v2: for a building's fit-out, will the furniture go through an open call, a DPS or a framework?

Input: the business IDs that could buy for the building (owner AND user, e.g. Senaatti + the hospital), a date.
Uses only Hilma notices published by that date. Evidence, in priority order (rule frozen in PROTOCOL.md):
  1. an active furniture DPS or framework of the buyer's own          -> DPS / FRAMEWORK
  2. how the buyer bought furniture most recently (past award notices, labelled by label_route.py,
     within the last 4 years)                                         -> that route
  3. the buyer has run its own furniture calls before                 -> OPEN
  4. nothing                                                          -> UNCLEAR
v1 (buying_route.check, own notices only) = steps 1, 3, 4: it ignores past call-offs.
"""
from __future__ import annotations
import datetime as dt, functools, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buying_route as br
import hilma_cache  # noqa: F401  (retry + disk cache)
from label_route import label

SEL = ("id,procedureId,datePublished,titleFi,cpvCodes,organisationNameFi,organisationNationalRegistrationNumber,mainType,procedureType,"
       "includesDynamicPurcharingSystem,includesFrameworkAgreement,isPlan,linkedNotices,isCancelled")


LOOSE = re.compile(r"kaluste|kalustu|huonekalu|möbler|furniture", re.I)
NOT_LOOSE = re.compile(r"ulkokalust|ulkotilo|ulkotila|kiintokalust|kierrät|virike|tarvik|aidat|leikkivälin|laboratoriokalust", re.I)


def loose_furniture(n: dict) -> bool:
    """Indoor loose furniture: a furniture word in the title and none of the excluded kinds (dev-period fix, 28.11.2026:
    CPV codes alone let outdoor furniture, fences, toys, recycled and fixed furniture, and school supplies through)."""
    t = n.get("titleFi") or ""
    return bool(LOOSE.search(t)) and not NOT_LOOSE.search(t)


@functools.lru_cache(maxsize=None)
def buyer_notices(bid: str, as_of: str) -> tuple:
    """The buyer's furniture notices published by as_of, newest first (up to 300)."""
    out = []
    for skip in (0, 100, 200):
        v = br.search({"search": "39*", "searchFields": "cpvCodes", "queryType": "full", "select": SEL, "orderby": "datePublished desc",
                       "filter": f"organisationNationalRegistrationNumber eq '{br.odata(bid)}' and datePublished le {as_of}T23:59:59Z and isCancelled eq false",
                       "top": 100, "skip": skip})
        out += [n for n in v if br.is_product(n, "39")]
        if len(v) < 100:
            break
    return tuple(out)


def predict(ids: list[str], as_of: dt.date, exclude_procedure: int | None = None) -> dict:
    a = as_of.isoformat()
    since = (as_of - dt.timedelta(days=365 * br.FRAMEWORK_YEARS)).isoformat()
    notes = [n for bid in ids for n in buyer_notices(bid, a) if n.get("procedureId") != exclude_procedure and loose_furniture(n)]
    notes.sort(key=lambda n: n["datePublished"], reverse=True)

    def active(n):
        s, e, _ = br.period(n)
        return s <= as_of + dt.timedelta(days=365) and e >= as_of

    own_sys = [n for n in notes if n.get("mainType") == "ContractNotices" and active(n)
               and (n.get("includesDynamicPurcharingSystem") or n.get("includesFrameworkAgreement"))]
    awards = [n for n in notes if n.get("mainType") == "ContractAwardNotices" and n["datePublished"][:10] >= since]
    calls = [n for n in notes if n.get("mainType") == "ContractNotices" and not n.get("isPlan")
             and not (n.get("includesDynamicPurcharingSystem") or n.get("includesFrameworkAgreement"))]
    ev = {"own_active_systems": len(own_sys), "past_awards": len(awards), "past_calls": len(calls)}

    # v1: own notices only
    if any(n.get("includesDynamicPurcharingSystem") for n in own_sys): v1 = "DPS"
    elif own_sys: v1 = "FRAMEWORK"
    elif calls: v1 = "OPEN"
    else: v1 = "UNCLEAR"

    # v2: add the buyer's most recent past purchase route
    basis = None
    if own_sys:
        v2, why = v1, f"own active {'DPS' if v1 == 'DPS' else 'framework'}: {own_sys[0]['titleFi'][:80]}"
        basis = own_sys[0]
    elif awards:
        last = awards[0]
        lab = label(last, a)
        v2, why = lab["route"], f"last furniture purchase {last['datePublished'][:10]} went {lab['route']}: {last['titleFi'][:80]} ({lab['basis']})"
        basis = last
    elif calls:
        v2, why = "OPEN", f"own furniture calls before, latest {calls[0]['datePublished'][:10]}"
        basis = calls[0]
    else:
        v2, why = "UNCLEAR", "no furniture notices by these buyers before this date"
    b = None
    if basis is not None:
        b = {"date": basis["datePublished"][:10], "title": (basis.get("titleFi") or "")[:120], "buyer": basis.get("organisationNameFi"),
             "notice": basis.get("id"), "type": basis.get("mainType"),
             "url": f"https://www.hankintailmoitukset.fi/fi/public/procedure/{basis.get('procedureId')}/enotice/{str(basis.get('id', '')).split('-')[-1]}/"}
    return {"v1": v1, "v2": v2, "why": why, "evidence": ev, "basis_notice": b}
