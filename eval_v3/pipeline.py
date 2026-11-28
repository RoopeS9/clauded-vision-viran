#!/usr/bin/env python3
"""eval_v3 data pipeline: the fixed versions of the route-test building blocks (eval_v3/PROTOCOL.md, Priority 1).

Each function fixes one defect found in route_test/ (which stays untouched; it is history):

  classify_notice(n, aliases=None, ...)   what kind of notice this is: building_purchase / framework_setup / call_off / other
  label_purchase(n, as_of=None, ...)      ground truth OPEN / DPS / FRAMEWORK_CALL_OFF, resolving the linked parent and its
                                          family, detecting framework call-offs, with decided_on from the eForms XML
  buyer_ids(unit)                         owner + user business IDs of a building unit or case file, de-duplicated
  product_match(n, industry="furniture")  product filter read from industries/<industry>.yaml (match: block)
  predict_route(ids, as_of, exclude_procedure, industry="furniture")
                                          route v2 with the leakage guards: the outcome's own procedure is excluded and
                                          every lookup (buyer notices, parent families) only sees notices published by as_of
  notice_url(n)                           a working link: never procedure/0; OLD-* -> TED URL, else 'hilma:<noticeNumber>'

All Hilma searches go through buying_route.search (patched by route_test/hilma_cache: retry on 429 + disk cache), looked up
at call time so tests can mock it. Full eForms XML is fetched from external-read/v1/notice/{id} and cached in eval_v3/.cache/.
"""
from __future__ import annotations

import base64
import datetime as dt
import functools
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for _p in (ROOT, os.path.join(ROOT, "route_test")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import yaml  # noqa: E402

import buying_route as br  # noqa: E402
import hilma_cache  # noqa: E402,F401  (retry + disk cache; replaces br.search)

CACHE = os.path.join(HERE, ".cache")
XML_URL = "https://api.hankintailmoitukset.fi/avp-eforms/external-read/v1/notice/{id}"
HILMA_URL = "https://www.hankintailmoitukset.fi/fi/public/procedure/{proc}/enotice/{num}/"
TED_URL = "https://ted.europa.eu/en/notice/-/detail/{ted}"

SEL = ("id,noticeId,noticeNumber,procedureId,datePublished,titleFi,descriptionFi,cpvCodes,organisationNameFi,"
       "organisationNationalRegistrationNumber,mainType,procedureType,includesDynamicPurcharingSystem,includesFrameworkAgreement,"
       "isPlan,linkedNotices,refOldNoticeTedPublicationId,tedPublicationId,isCancelled,noticeResultTotalAmount,winnerOrganisations")
FAMILY_SEL = ("id,noticeId,procedureId,datePublished,titleFi,organisationNameFi,organisationNationalRegistrationNumber,mainType,"
              "includesDynamicPurcharingSystem,includesFrameworkAgreement,tedPublicationId,refOldNoticeTedPublicationId")

# ---------- word lists ----------
DPS_WORDS = re.compile(r"\(DPS\)|\bDPS\b|dynaami", re.I)                      # = route_test/label_route.DPS_WORDS
V2_FW_WORDS = re.compile(r"puitejärjestely|puitesopimu|minikilpailu|kevennetty kilpailutus", re.I)  # = label_route.FW_WORDS
CALL_OFF_WORDS = re.compile(
    r"minikilpailu|kevennet\w* kilpailu|sisäi\w* kilpailu|förnyad konkurrens|\bavrop|mini-?competition|call-?off|"
    r"(puitejärjestel|puitesopimu|hankintajärjestelm|\bDPS)[\w:]*\s+(perusteella|kautta|alaisuudessa|sisällä|sisäi)|"
    r"(puitejärjestelystä|puitesopimuksesta)\s+tila", re.I)
SETUP_WORDS = re.compile(r"puitejärjestely|puitesopimu|ramavtal|framework agreement|dynaami\w* hankintajärjestelm|\bDPS\b", re.I)
FITOUT_WORDS = re.compile(r"ensikal|ensikertais|irtokalust|kalustami|kalustus|kalusteet|kalustehankin|möblering", re.I)
BUILDING_WORDS = re.compile(
    r"koulu|päiväkod|päiväkoti|kirjasto|sairaala|kampus|asema\b|paloasem|pelastusasem|monitoimi|uudisrakennu|rakennuksen|"
    r"talo(?!u)|villa\b|keskuksen|terveyskesk|hyvinvointikesk|palvelukesk|palvelutalo|hoivakoti|kampuksen|lukio|opisto|areena|"
    r"virastotal|skola|daghem|bibliotek|sjukhus", re.I)
MANY_BUILDINGS = re.compile(r"koulujen|päiväkotien|kirjastojen|toimipisteiden|kohteiden|yksiköiden|kiinteistöjen|tilojen kalust", re.I)
FURNITURE_EXTRA = re.compile(r"hylly|tuoli|sohva|pöyd|pöytä|sänky|sänk|säng|kaappi|kaapi|istuin|verho|säilytyskalust", re.I)
OTHER_WORDS = re.compile(r"työkalu|työvälin|muutto|muuttopalvel|siivous|kuljetuspalvel|"
                         r"ulkokalust|ulkotilo|ulkotila|leikkivälin|kiintokalust|kiintokalustu|kierrät|tarvik|aidat", re.I)
TED_ID = re.compile(r"^\d{1,7}-\d{4}$")


# ---------- small helpers ----------
def _day(s) -> str | None:
    return str(s)[:10] if s else None


def _proc(v) -> int | None:
    """procedureId as int, None for missing or 0 (OLD-* notices have procedureId 0: not a procedure key)."""
    try:
        v = int(v)
    except (TypeError, ValueError):
        return None
    return v or None


def _published_by(n: dict, as_of: str | None) -> bool:
    return as_of is None or (_day(n.get("datePublished")) or "9999") <= as_of


def _as_of_str(as_of) -> str | None:
    if as_of is None:
        return None
    return as_of.isoformat() if isinstance(as_of, (dt.date, dt.datetime)) else str(as_of)[:10]


def _ted(v) -> str | None:
    v = str(v or "").strip()
    return v if TED_ID.match(v) else None


def _same_title(a, b) -> bool:
    """Same competition by title: word overlap (Jaccard) of at least 0.5."""
    wa, wb = (set(re.findall(r"[a-zåäö0-9]{3,}", (s or "").lower())) for s in (a, b))
    return bool(wa and wb) and len(wa & wb) / len(wa | wb) >= 0.5


# ---------- 6. links ----------
def notice_url(n: dict) -> str:
    """Working link to a notice. eForms notices with a procedure: the Hilma enotice page. OLD-* notices (procedureId 0) and
    anything without a procedure: the TED page when the notice has a TED publication id (tedPublicationId, else a TED-format
    refOldNoticeTedPublicationId, else the OJS number), otherwise the plain text 'hilma:<noticeNumber>'. Never 'procedure/0'."""
    nid = str(n.get("id") or "")
    proc = _proc(n.get("procedureId"))
    num = n.get("noticeId") or (nid.split("-")[-1] if nid else None)
    if proc and not nid.startswith("OLD-") and num:
        return HILMA_URL.format(proc=proc, num=num)
    ted = _ted(n.get("tedPublicationId")) or _ted(n.get("refOldNoticeTedPublicationId"))
    if not ted:
        m = re.match(r"^(\d{4})/S \d+-0*(\d+)$", str(n.get("noticeOjsNumber") or ""))
        ted = f"{m.group(2)}-{m.group(1)}" if m else None
    if ted:
        return TED_URL.format(ted=ted)
    return f"hilma:{n.get('noticeNumber') or nid}"


# ---------- 4. product filter per industry ----------
@functools.lru_cache(maxsize=None)
def industry_match(industry: str = "furniture") -> dict:
    """The match: block of industries/<industry>.yaml, compiled. Keys: cpv_prefixes (search + match), cpv_is_enough (a CPV
    code alone is a match), exclude_cpv_prefixes, title_words, exclude_title_words (regex fragments, case-insensitive)."""
    path = os.path.join(ROOT, "industries", f"{industry}.yaml")
    with open(path) as f:
        ind = yaml.safe_load(f)
    m = ind.get("match")
    if not m:  # no match: block yet -> any CPV code under the industry's divisions
        m = {"cpv_prefixes": ind.get("cpv_divisions") or [], "cpv_is_enough": True}

    def rx(words):
        return re.compile("|".join(words), re.I) if words else None
    return {"cpv_prefixes": tuple(str(c) for c in m.get("cpv_prefixes") or ind.get("cpv_divisions") or ()),
            "cpv_is_enough": bool(m.get("cpv_is_enough", False)),
            "exclude_cpv_prefixes": tuple(str(c) for c in m.get("exclude_cpv_prefixes") or ()),
            "title": rx(m.get("title_words")), "exclude": rx(m.get("exclude_title_words"))}


def product_match(n: dict, industry: str = "furniture") -> bool:
    """Is this notice about the industry's product? (a CPV code under cpv_prefixes when cpv_is_enough, or a title word) and no
    excluded title word. For furniture this is exactly route_test.route_predict.loose_furniture (indoor loose furniture)."""
    m = industry_match(industry)
    title = n.get("titleFi") or ""
    if m["exclude"] is not None and m["exclude"].search(title):
        return False
    if m["title"] is not None and m["title"].search(title):
        return True
    if m["cpv_is_enough"]:
        codes = str(n.get("cpvCodes") or "").split()
        return any(c.startswith(m["cpv_prefixes"]) and not (m["exclude_cpv_prefixes"] and c.startswith(m["exclude_cpv_prefixes"]))
                   for c in codes)
    return False


# ---------- 3. buyer identity ----------
def buyer_ids(unit: dict) -> list[str]:
    """Owner + user business IDs, de-duplicated, owners first. Reads an eval_v3 building unit (owner_ids, primary_buyer_id,
    user_ids) or a signal case file / its project (project.owner_ids, project.buyer.buyer_id, project.buyer.user_ids)."""
    proj = unit.get("project", unit)
    buyer = proj.get("buyer") or {}
    owners = list(unit.get("owner_ids") or []) + list(proj.get("owner_ids") or []) + [unit.get("primary_buyer_id"), buyer.get("buyer_id")]
    users = list(unit.get("user_ids") or []) + list(buyer.get("user_ids") or [])
    out = []
    for b in owners + users:
        b = re.sub(r"\s+", "", str(b or ""))
        if b and b not in out:
            out.append(b)
    return out


# ---------- parent notice and its family ----------
def parent_ids(n: dict) -> list[str]:
    """TED ids of the notices this one points to: linkedNotices, plus a TED-format refOldNoticeTedPublicationId. Its own
    tedPublicationId is never its parent."""
    own = n.get("tedPublicationId")
    ids = [p for p in str(n.get("linkedNotices") or "").split() if p]
    ref = _ted(n.get("refOldNoticeTedPublicationId"))
    if ref:
        ids.append(ref)
    out = []
    for p in ids:
        if p != own and p not in out:
            out.append(p)
    return out


def parent_family(ted_id: str, as_of=None) -> list[dict]:
    """The parent notice (tedPublicationId = ted_id) and every notice pointing to it (refOldNoticeTedPublicationId = ted_id).
    With as_of, only notices published by that date: filtered in the query AND again on the result (no look-ahead even if the
    index or a mock ignores the filter)."""
    a = _as_of_str(as_of)
    until = f" and datePublished le {a}T23:59:59Z" if a else ""
    fam = br.search({"search": "*", "filter": f"(refOldNoticeTedPublicationId eq '{br.odata(ted_id)}' or tedPublicationId eq '{br.odata(ted_id)}'){until}",
                     "select": FAMILY_SEL, "top": 50})
    return [f for f in fam if _published_by(f, a)]


def resolve_parent(n: dict, as_of=None) -> dict:
    """Summary of n's linked parents and their families, as of a date. Keys: parents, family (notices), parent_notice (the
    parent itself if it is in Hilma), dps (a family member is a DPS), other_buyers (business IDs other than n's buyer),
    own_framework_elsewhere (the buyer's own framework notice in a different procedure), same_procedure (family members in
    n's procedure)."""
    own_id = n.get("organisationNationalRegistrationNumber")
    own_proc = _proc(n.get("procedureId"))
    out = {"parents": parent_ids(n), "family": [], "parent_notice": None, "dps": False, "dps_parent": None,
           "other_buyers": [], "own_framework_elsewhere": False, "same_procedure": 0, "first_parent": None}
    for p in out["parents"]:
        fam = [f for f in parent_family(p, as_of) if f.get("id") != n.get("id")]
        if not fam:
            continue
        out["first_parent"] = out["first_parent"] or p
        out["family"] += fam
        for f in fam:
            if f.get("tedPublicationId") == p and out["parent_notice"] is None:
                out["parent_notice"] = f
            if f.get("includesDynamicPurcharingSystem") or DPS_WORDS.search(f.get("titleFi") or ""):
                out["dps"] = True
                out["dps_parent"] = out["dps_parent"] or p
            bid = f.get("organisationNationalRegistrationNumber")
            if bid and bid != own_id and bid not in out["other_buyers"]:
                out["other_buyers"].append(bid)
            fp = _proc(f.get("procedureId"))
            if own_proc and fp == own_proc:
                out["same_procedure"] += 1
            elif bid == own_id and f.get("includesFrameworkAgreement") and (fp is None or fp != own_proc):
                # the buyer's own framework in another procedure = a call-off under it, unless n is that framework's own award
                # (n has the framework flag and the same title: e.g. a pre-eForms call awarded in eForms)
                if not (n.get("includesFrameworkAgreement") and _same_title(n.get("titleFi"), f.get("titleFi"))):
                    out["own_framework_elsewhere"] = True
    return out


# ---------- 1. notice classification ----------
def _alias_hit(text: str, aliases) -> str | None:
    t = (text or "").lower()
    for a in aliases or []:
        a = (a or "").strip().lower()
        if len(a) >= 4 and re.search(r"(?<![a-zåäö0-9])" + re.escape(a), t):
            return a
    return None


def classify_notice(n: dict, aliases=None, industry: str = "furniture", as_of=None, parent: dict | None = None,
                    resolve: bool = True) -> dict:
    """What kind of notice is this, for a building's fit-out? Returns {"kind", "why"}, kind exactly one of
      building_purchase  one building's fit-out: the title/text names a building alias, or fit-out words + a building word
      framework_setup    a call or award that creates a framework or DPS (incl. re-tenders of an expiring framework)
      call_off           an order under an existing framework or DPS
      other              not the product (tools, moves, outdoor, fixed furniture, supplies, non-furniture) or no building named
    Precedence: other (not the product) > call_off > building_purchase (alias, or first-furnishing words + a building) >
    framework_setup > building_purchase (a building word in the title) > other. For furniture the product gate is
    product_match, widened to shelves/chairs/sofas/beds/cabinets/curtains with a 391x CPV code.
    The linked parent is resolved (as of as_of) unless `parent` is given or resolve=False."""
    title = n.get("titleFi") or ""
    text = title + " " + (n.get("descriptionFi") or "")
    award = n.get("mainType") == "ContractAwardNotices"
    dps_flag, fw_flag = bool(n.get("includesDynamicPurcharingSystem")), bool(n.get("includesFrameworkAgreement"))

    if not product_match(n, industry):
        # furniture only: shelves, chairs, sofas, beds, cabinets, curtains with a 391x CPV code are furniture too, though
        # route v2's loose_furniture filter (product_match) needs a furniture word in the title
        ex = industry_match(industry)["exclude"]
        extra = industry == "furniture" and FURNITURE_EXTRA.search(title) and not (ex and ex.search(title)) \
            and any(c.startswith("391") for c in str(n.get("cpvCodes") or "").split())
        if not extra:
            return {"kind": "other", "why": f"not {industry} by the product filter (CPV/title words/exclusions): {title[:80]}"}
    m = OTHER_WORDS.search(title)
    if m:
        return {"kind": "other", "why": f"title says '{m.group(0)}' (tools, moves, outdoor, fixed furniture or supplies)"}

    # call-offs
    if dps_flag and award:
        return {"kind": "call_off", "why": "award notice with the DPS flag: a contract awarded under a DPS"}
    m = CALL_OFF_WORDS.search(title)
    if m:
        return {"kind": "call_off", "why": f"call-off wording in title: '{m.group(0)}'"}
    if DPS_WORDS.search(title) and award:
        return {"kind": "call_off", "why": "award notice with DPS in its title"}
    if parent is None and resolve and parent_ids(n):
        parent = resolve_parent(n, as_of)
    if parent and parent.get("family"):
        if parent["dps"]:
            return {"kind": "call_off", "why": f"linked parent {parent['dps_parent']} is a DPS (family of {len(parent['family'])} notices)"}
        if parent["other_buyers"]:
            return {"kind": "call_off", "why": f"linked parent {parent['first_parent']} is shared with {len(parent['other_buyers'])} other buyers"}
        if parent["own_framework_elsewhere"]:
            return {"kind": "call_off", "why": f"linked parent {parent['first_parent']} is the buyer's own framework in another procedure"}

    # one building's fit-out (named)
    hit = _alias_hit(text, aliases)
    if hit:
        return {"kind": "building_purchase", "why": f"names the building ('{hit}')"}
    if FITOUT_WORDS.search(title) and BUILDING_WORDS.search(title) and not MANY_BUILDINGS.search(title) \
            and re.search(r"ensikal|ensikertais", title, re.I):
        return {"kind": "building_purchase", "why": "first-furnishing words and a building in the title"}

    # framework / DPS set-up (incl. re-tenders)
    if dps_flag or fw_flag:
        return {"kind": "framework_setup", "why": f"the buyer's own competition with the {'DPS' if dps_flag else 'framework'} flag, no call-off sign"}
    m = SETUP_WORDS.search(title)
    if m:
        return {"kind": "framework_setup", "why": f"'{m.group(0)}' in the title, no call-off wording"}

    if MANY_BUILDINGS.search(title):
        return {"kind": "other", "why": "furniture for many buildings, not one building's fit-out"}
    if BUILDING_WORDS.search(title):
        return {"kind": "building_purchase", "why": "a building in the title" + (" with fit-out words" if FITOUT_WORDS.search(title) else "")}
    return {"kind": "other", "why": "furniture, but no building (or alias) and no framework named"}


# ---------- eForms XML: decision date ----------
def fetch_notice_json(notice_id) -> dict | None:
    """external-read/v1/notice/{id} response (JSON with base64 'eForm'), cached in eval_v3/.cache/notice_<id>.json.
    None when the notice can't be fetched (e.g. OLD-* notices, no API key)."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"notice_{notice_id}.json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    br.load_env()
    key = os.environ.get("HILMA_API_KEY")
    if not key:
        return None
    req = urllib.request.Request(XML_URL.format(id=notice_id), headers={"Ocp-Apim-Subscription-Key": key})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            d = json.load(r)
    except Exception:  # noqa: BLE001  (a missing XML only means no decided_on)
        return None
    with open(path, "w") as f:
        json.dump(d, f)
    return d


def fetch_notice_xml(notice_id) -> str | None:
    d = fetch_notice_json(notice_id)
    if not d or not d.get("eForm"):
        return None
    return base64.b64decode(d["eForm"]).decode("utf-8", "replace")


def decision_date(xml_text: str) -> tuple[str | None, str | None]:
    """(date, basis) of the purchase decision from an eForms award notice: the earliest BT-1451 winner decision date
    (efac:SettledContract/cbc:AwardDate), else the earliest BT-145 contract conclusion date (efac:SettledContract/cbc:IssueDate).
    Placeholder dates before 2005 (e.g. cac:TenderResult/cbc:AwardDate 2000-01-01) are ignored."""
    if not xml_text:
        return None, None
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None, None
    award, issue = [], []
    for sc in root.iter():
        if not sc.tag.endswith("}SettledContract"):
            continue
        for c in sc:
            v = (c.text or "").strip()[:10]
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", v) or v < "2005-01-01":
                continue
            if c.tag.endswith("}AwardDate"):
                award.append(v)
            elif c.tag.endswith("}IssueDate"):
                issue.append(v)
    if award:
        return min(award), "BT-1451 winner decision date (SettledContract/AwardDate)"
    if issue:
        return min(issue), "BT-145 contract conclusion date (SettledContract/IssueDate)"
    return None, None


# ---------- 2. labeller ----------
def label_purchase(n: dict, as_of=None, fetch_xml: bool = True, aliases=None, industry: str = "furniture") -> dict:
    """Route of a purchase, in the night's vocabulary: OPEN / DPS / FRAMEWORK_CALL_OFF (+ own_framework_setup when the buyer's
    own competition creates a framework or DPS). Fixes route_test/label_route.label:
      (a) the linked parent and its family are resolved (as of as_of; None = everything, for ground truth). DPS call-offs often
          have the DPS flag unset (Vaaranlampi: parent 581697-2021, shared with 32 buyers' DPS notices).
      (b) framework call-offs are detected even with the framework flag set (call-off wording, joint parent, own framework
          in another procedure), and 'puitejärjestely' in a title without call-off wording is a set-up (OPEN), not a call-off.
      (c) decided_on is read from the award's eForms XML (BT-1451, else BT-145); published_on is kept.
    Returns {label, own_framework_setup, basis, kind, kind_why, parent, family_size, other_buyers, decided_on, decided_basis,
             published_on, url, notice, title, buyer_id, value_eur}."""
    a = _as_of_str(as_of)
    title = n.get("titleFi") or ""
    dps_flag, fw_flag = bool(n.get("includesDynamicPurcharingSystem")), bool(n.get("includesFrameworkAgreement"))
    par = resolve_parent(n, a) if parent_ids(n) else {"parents": [], "family": [], "dps": False, "other_buyers": [],
                                                      "own_framework_elsewhere": False, "first_parent": None, "dps_parent": None}
    kind = classify_notice(n, aliases=aliases, industry=industry, as_of=a, parent=par)
    own_setup = False
    callwords = CALL_OFF_WORDS.search(title)
    if dps_flag or DPS_WORDS.search(title):
        lab, basis = "DPS", "DPS flag" if dps_flag else "DPS in title"
    elif par["dps"]:
        lab, basis = "DPS", f"linked parent {par['dps_parent']} is a DPS (shared with {len(par['other_buyers'])} other buyers)"
    elif callwords:
        lab, basis = "FRAMEWORK_CALL_OFF", f"call-off wording in title: '{callwords.group(0)}'"
    elif par["other_buyers"]:
        lab, basis = "FRAMEWORK_CALL_OFF", f"linked parent {par['first_parent']} is shared with {len(par['other_buyers'])} other buyers' notices"
    elif par["own_framework_elsewhere"]:
        lab, basis = "FRAMEWORK_CALL_OFF", f"linked parent {par['first_parent']} is the buyer's own framework in another procedure"
    else:
        lab, basis = "OPEN", f"own competition (procedure {n.get('procedureType') or 'unknown'})"
        if fw_flag or SETUP_WORDS.search(title):
            own_setup = True
            basis += ", creating the buyer's own framework"
    if lab == "DPS" and n.get("mainType") == "ContractNotices" and not par["dps"] and not callwords:
        own_setup = True  # the buyer's own DPS set-up notice
    decided, dbasis = None, None
    if fetch_xml and n.get("mainType") == "ContractAwardNotices" and str(n.get("id") or "").startswith("EF-"):
        decided, dbasis = decision_date(fetch_notice_xml(n.get("noticeId") or str(n["id"]).split("-")[-1]))
    return {"label": lab, "own_framework_setup": own_setup, "basis": basis, "kind": kind["kind"], "kind_why": kind["why"],
            "parent": par["first_parent"], "family_size": len(par["family"]), "other_buyers": len(par["other_buyers"]),
            "decided_on": decided, "decided_basis": dbasis, "published_on": _day(n.get("datePublished")),
            "url": notice_url(n), "notice": n.get("id"), "title": title, "buyer_id": n.get("organisationNationalRegistrationNumber"),
            "value_eur": n.get("noticeResultTotalAmount")}


def label_v2(n: dict, as_of=None) -> dict:
    """route_test/label_route.label, reproduced rule for rule (frozen v2 vocabulary OPEN / DPS / FRAMEWORK), but with the
    parent family filtered to notices published by as_of on the result too, and without its process-wide lru_cache."""
    a = _as_of_str(as_of)
    title = n.get("titleFi") or ""
    own_id = n.get("organisationNationalRegistrationNumber")
    if n.get("includesDynamicPurcharingSystem") or DPS_WORDS.search(title):
        return {"route": "DPS", "basis": "DPS flag or '(DPS)' in title"}
    for p in [p for p in (n.get("linkedNotices") or "").split() if p]:
        fam = parent_family(p, a)
        others = [f for f in fam if f.get("organisationNationalRegistrationNumber") != own_id]
        if any(f.get("includesDynamicPurcharingSystem") or DPS_WORDS.search(f.get("titleFi") or "") for f in fam):
            return {"route": "DPS", "basis": f"linked parent {p} is a DPS (shared with {len(others)} other buyers' notices)", "parent": p}
        if others:
            return {"route": "FRAMEWORK", "basis": f"linked parent {p} is shared with {len(others)} other buyers' notices", "parent": p}
    if V2_FW_WORDS.search(title) and not n.get("includesFrameworkAgreement"):
        return {"route": "FRAMEWORK", "basis": "call-off wording in title"}
    out = {"route": "OPEN", "basis": f"own competition (procedure {n.get('procedureType')})"}
    if n.get("includesFrameworkAgreement"):
        out["own_framework"] = True
    return out


# ---------- 5. predictor with leakage guards ----------
V2_TO_NIGHT = {"OPEN": "OPEN", "DPS": "DPS", "FRAMEWORK": "FRAMEWORK_CALL_OFF", "UNCLEAR": "UNKNOWN"}


def buyer_notices(bid: str, as_of, industry: str = "furniture") -> list[dict]:
    """The buyer's product notices published by as_of (query filter AND result filter), not cancelled, newest first (<= 300)."""
    a = _as_of_str(as_of)
    cpv = industry_match(industry)["cpv_prefixes"]
    q = " OR ".join(f"{c}*" for c in cpv)
    out = []
    for skip in (0, 100, 200):
        v = br.search({"search": q, "searchFields": "cpvCodes", "queryType": "full", "select": SEL, "orderby": "datePublished desc",
                       "filter": f"organisationNationalRegistrationNumber eq '{br.odata(bid)}' and datePublished le {a}T23:59:59Z and isCancelled eq false",
                       "top": 100, "skip": skip})
        out += [n for n in v if _published_by(n, a) and not n.get("isCancelled")]
        if len(v) < 100:
            break
    return out


def predict_route(ids, as_of, exclude_procedure, industry: str = "furniture", exclude_notices=(), labeller: str = "v2") -> dict:
    """Route v2 (route_test/route_predict.predict, frozen 00aca4c) with the leakage guards:
      - the outcome's own procedure(s) are excluded: exclude_procedure is an id or a list of ids, int or str ("8386" == 8386).
        procedureId 0 (OLD-* notices) is not a procedure key: pass OLD outcomes in exclude_notices (notice ids) instead. v2
        compared raw values, so None/0 dropped every OLD-* notice from the history.
      - buyer notices and parent-family lookups only use notices published by as_of (filtered in the query and on the result).
    Pass exclude_procedure=None explicitly when there is no known outcome.
    labeller "v2" labels past purchases with label_route's rule (label_v2); "v3" uses label_purchase (no XML fetch).
    Returns the v2 dict (v1, v2, why, evidence, basis_notice) plus route (night vocabulary: OPEN / DPS / FRAMEWORK_CALL_OFF /
    UNKNOWN), as_of, excluded."""
    as_of = as_of if isinstance(as_of, dt.date) else dt.date.fromisoformat(str(as_of)[:10])
    a = as_of.isoformat()
    if exclude_procedure is None or isinstance(exclude_procedure, (int, str)):
        exclude_procedure = [exclude_procedure]
    procs = {p for p in (_proc(x) for x in exclude_procedure) if p}
    skip_ids = {str(x) for x in exclude_notices or ()}
    since = (as_of - dt.timedelta(days=365 * br.FRAMEWORK_YEARS)).isoformat()
    seen, notes = set(), []
    for bid in dict.fromkeys(i for i in ids if i):
        for n in buyer_notices(bid, a, industry):
            if n.get("id") in seen or _proc(n.get("procedureId")) in procs or str(n.get("id")) in skip_ids:
                continue
            if not product_match(n, industry):
                continue
            seen.add(n.get("id"))
            notes.append(n)
    notes.sort(key=lambda n: n["datePublished"], reverse=True)

    def active(n):
        s, e, _ = br.period(n)
        return s <= as_of + dt.timedelta(days=365) and e >= as_of

    def system(n):
        return n.get("includesDynamicPurcharingSystem") or n.get("includesFrameworkAgreement")

    own_sys = [n for n in notes if n.get("mainType") == "ContractNotices" and active(n) and system(n)]
    awards = [n for n in notes if n.get("mainType") == "ContractAwardNotices" and n["datePublished"][:10] >= since]
    calls = [n for n in notes if n.get("mainType") == "ContractNotices" and not n.get("isPlan") and not system(n)]
    ev = {"own_active_systems": len(own_sys), "past_awards": len(awards), "past_calls": len(calls)}

    if any(n.get("includesDynamicPurcharingSystem") for n in own_sys): v1 = "DPS"
    elif own_sys: v1 = "FRAMEWORK"
    elif calls: v1 = "OPEN"
    else: v1 = "UNCLEAR"

    basis, word = None, industry.replace("_", " ")
    if own_sys:
        v2, why, basis = v1, f"own active {'DPS' if v1 == 'DPS' else 'framework'}: {own_sys[0]['titleFi'][:80]}", own_sys[0]
    elif awards:
        last = awards[0]
        if labeller == "v3":
            lab = label_purchase(last, a, fetch_xml=False, industry=industry)
            route = {"FRAMEWORK_CALL_OFF": "FRAMEWORK"}.get(lab["label"], lab["label"])
            lab = {"route": route, "basis": lab["basis"]}
        else:
            lab = label_v2(last, a)
        v2, why, basis = lab["route"], f"last {word} purchase {last['datePublished'][:10]} went {lab['route']}: {last['titleFi'][:80]} ({lab['basis']})", last
    elif calls:
        v2, why, basis = "OPEN", f"own {word} calls before, latest {calls[0]['datePublished'][:10]}", calls[0]
    else:
        v2, why = "UNCLEAR", f"no {word} notices by these buyers before this date"
    b = None
    if basis is not None:
        b = {"date": basis["datePublished"][:10], "title": (basis.get("titleFi") or "")[:120], "buyer": basis.get("organisationNameFi"),
             "notice": basis.get("id"), "type": basis.get("mainType"), "procedure": _proc(basis.get("procedureId")), "url": notice_url(basis)}
    return {"v1": v1, "v2": v2, "route": V2_TO_NIGHT[v2], "why": why, "evidence": ev, "basis_notice": b, "as_of": a,
            "excluded": {"procedures": sorted(procs), "notices": sorted(skip_ids)}, "industry": industry}
