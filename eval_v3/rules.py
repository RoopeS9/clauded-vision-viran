#!/usr/bin/env python3
"""eval_v3 route predictor v3 (eval_v3/PROTOCOL.md, "Predictors"). Developed on train units only (eval_v3/TRAIN.md).

FROZEN_RULES
============
predict_v3(unit, as_of=unit["prediction_date"]) -> {route, why, rule, evidence[], v2_route, coverage, steps}
route in OPEN / DPS / FRAMEWORK_CALL_OFF / INSIDE_CONSTRUCTION_CONTRACT / LEASE_OR_LIFECYCLE / UNKNOWN.

Inputs, all as of the prediction date (completion - 12 months; pipeline date guards: query filter AND result filter):
  IDs       pipeline.buyer_ids(unit): owner_ids + primary_buyer_id + user_ids.
  history   the IDs' furniture notices (pipeline.buyer_notices, pipeline.product_match), not cancelled, minus the outcome's
            procedure(s)/notices when known.
  coverage  coverage.coverage_check(unit, as_of): active own / central / joint frameworks and DPSs (see coverage.py) with
            evidence of use (own, named in the eForms contracting parties or notice text, past call-off).
  texts     the unit's construction_notices published by as_of: title || description || eForms XML text.
  product line  a framework/DPS only counts for this building if covers_line(title, building_class(unit)): generic titles
            ('Irtokalusteet', 'Kalusteet 2019-2025'), 'julkitila', or the building's line (school: koulu/oppilas/oppimis/
            opetus/luokka/lukio/kampus/opisto; daycare: päiväko/varhaiskas/lasten/oppilas; library: kirjasto; health: sairaala/
            terveys/hoito/toimisto; care: hoiva/senior/asumis/lastenko/toimisto; rescue: toimisto/pelastus; other: toimisto).
            Storage, lab, outdoor, kitchen titles never count unless they name the line.

Steps, first that applies wins (ORDER):
  1 inside               a construction-notice sentence matches INSIDE_WORDS ("kalusteineen" not preceded by a letter, so not
                         "kiintokalusteineen"; "irtokalusteineen"; "(irto)kalusteet sisältyvät/kuuluvat urakkaan|hankintaan|
                         toimitukseen"; "urakkaan sisältyy (myös) (irto)kalust...") and the same sentence has no exclusion word
                         (NOT_INSIDE: ei sisälly/kuulu, erillis-, erikseen, lukuun ottamatta, pois lukien, ulkopuolella,
                         tilaajan hankinta)                                         -> INSIDE_CONSTRUCTION_CONTRACT
  2 own_system           an active own framework/DPS of the line (scope own, classify_notice = framework_setup, active:
                         start <= as_of + 365 d and end >= as_of)                   -> DPS if a DPS, else FRAMEWORK_CALL_OFF
  3 past_calloff         among the IDs' furniture award notices of the last 4 years (labelled by pipeline.label_purchase, as
                         of as_of, incl. parent-family resolution: Hansel's 581697-2021 family is a DPS), the most recent
                         DPS / FRAMEWORK_CALL_OFF one (PAST_MODE "any"); a FRAMEWORK_CALL_OFF whose only sign is a linked parent
                         shared with exactly one other buyer and no call-off words is read as OPEN (predecessor ID)
                                                                              -> DPS / FRAMEWORK_CALL_OFF
  4 joint_central_used   an active central/joint system of the line that the buyer used (a past call-off links to it or
                         repeats its name)                                          -> DPS if a DPS, else FRAMEWORK_CALL_OFF
  5 joint_central_named  an active central/joint system of the line whose eForms XML lists the buyer as a contracting party
                         (or whose text names the buyer: ID, or the name minus its last 3 letters)
                                                                              -> DPS if a DPS, else FRAMEWORK_CALL_OFF
  6 own_calls            own furniture contract notices (no system flag, not plans) at any date, or own OPEN awards of
                         the last 4 years                                           -> OPEN
  7 lease                a construction notice matches LEASE_WORDS (elinkaarihanke/-malli/-urakka/-palvelu/-tuottaja/
                         -vastuu/-sopimus/-toteutus, (kiinteistö)leasing, vuokrahankinta, vuokramalli, PPP; not
                         'elinkaaritaloudellinen')                                  -> LEASE_OR_LIFECYCLE
  8 none                                                                      -> UNKNOWN
v2_route = pipeline.predict_route(IDs, as_of, ...)["route"] (frozen v2 with leakage guards), reported alongside.
Train evidence for each choice: eval_v3/TRAIN.md.
"""
from __future__ import annotations

import datetime as dt
import functools
import re

from eval_v3 import coverage as C
from eval_v3 import pipeline as P

br = P.br

ROUTES = ("OPEN", "DPS", "FRAMEWORK_CALL_OFF", "INSIDE_CONSTRUCTION_CONTRACT", "LEASE_OR_LIFECYCLE", "UNKNOWN")

# ---------- silent-reason word rules (construction notice text: title + description + eForms XML text) ----------
# furniture inside the construction contract: "kalusteineen" (not fixed furniture "kiintokalusteineen"), "irtokalusteineen",
# or loose furniture stated to be part of the contract
INSIDE_WORDS = re.compile(
    r"(?<![a-zåäö])(?:irto)?kalusteineen|kalusteineen\s+ja\s+varusteineen|"
    r"(?:irto)?kalust\w*\s+(?:sisältyv\w*|kuuluv\w*)\s+(?:urakkaan|hankintaan|toimitukseen)|"
    r"urakkaan\s+(?:sisältyy|kuuluu)\s+(?:myös\s+)?(?:irto)?kalust", re.I)
# a sentence that excludes the furniture from the contract (negation guard for INSIDE_WORDS)
NOT_INSIDE = re.compile(r"\bei\s+sisäl|eivät\s+sisälly|ei\s+kuulu|eivät\s+kuulu|erillis\w*|erikseen|lukuun\s+ottamatta|"
                        r"pois\s+lukien|ulkopuolell|tilaajan\s+hankin", re.I)
# leased building or life-cycle / PPP contract
LEASE_WORDS = re.compile(
    r"elinkaarihank\w*|elinkaarimalli\w*|elinkaariurak\w*|elinkaaripalvelu\w*|elinkaarituottaj\w*|elinkaarivastuu\w*|"
    r"elinkaarisopimu\w*|elinkaaritoteutu\w*|(?:kiinteistö)?leasing\w*|vuokrahankin\w*|vuokramalli\w*|\bPPP\b", re.I)
SENT = re.compile(r"(?<=[.!?;])\s+|\s+\|\|\s+")

# rule order: the first step that applies wins (decided on train, eval_v3/TRAIN.md)
ORDER = ("inside", "own_system", "past_calloff", "joint_central_used", "joint_central_named", "own_calls", "lease")
CALLS_YEARS = None  # own_calls: own contract notices of any age (None, frozen) or only the last N years (train variant)
PAST_MODE = "any"   # "last": only the most recent award decides; "any": the most recent call-off among the awards of the last 4 years


# ---------- product line: does a framework/DPS cover THIS building's loose furniture? ----------
BUILDING_CLASS = [  # (class, regex on building_type + name)
    ("library", r"kirjasto|bibliotek|library"),
    ("rescue_station", r"paloasem|pelastusasem|rescue|fire station|räddning"),
    ("hospital_health", r"sairaala|terveys|hyvinvointikesk|sote|hospital|health|sjukhus|psykiatr"),
    ("daycare", r"päiväko|daycare|varhaiskas|daghem|esikoulu"),
    ("care_home", r"hoiva|palvelutalo|palvelukoti|vanhain|care_home|care home|asumis|koulukoti|lastenkoti"),
    ("school", r"koulu|school|lukio|kampus|campus|opisto|oppilaitos|skola|gymnas|monitoimitalo"),
]
LINE_WORDS = {  # framework title words that cover each building class (besides generic titles and "julkitila")
    "school": r"koulu|oppila|oppimis|opetus|luokka|lukio|kampus|opisto|skol",
    "daycare": r"päiväko|varhaiskas|lasten(?!kod)|oppila|daghem",
    "library": r"kirjasto|bibliotek",
    "hospital_health": r"sairaala|terveys|hoito|vastaanot|toimisto|potilas",
    "care_home": r"hoiva|senior|asumis|lastenko|toimisto",
    "rescue_station": r"toimisto|pelastus",
    "other": r"toimisto",
}
LINE_GENERIC = re.compile(r"^(hankin\w*|puite\w*|puitej\w*|kalust\w*|irtokalust\w*|irtaim\w*|möbler|sekä|muut|ja|och|dps|"
                          r"jälki\w*|korjaus\w*|uusi|vuosille|yhteishankin\w*|hank|kaupun\w*|kunna\w*|\d+)$", re.I)


def building_class(unit: dict) -> str:
    t = f"{unit.get('building_type') or ''} {unit.get('name') or ''}".lower()
    for k, rx in BUILDING_CLASS:
        if re.search(rx, t):
            return k
    return "other"


def covers_line(title: str, bclass: str) -> bool:
    """A framework/DPS covers the building's loose furniture if its title is generic ('Irtokalusteet', 'Kalusteet 2019-2025'),
    names public spaces ('julkitila'), or names the building's line (school: koulu/oppilas/oppimis..., library: kirjasto,
    health: sairaala/toimisto ...). An office-furniture framework does not cover a school; a library-furniture one covers only a library."""
    t = re.sub(r"\(dps\)|20\d\d\s*[–-]\s*20\d\d", " ", (title or "").lower())
    if re.search(r"julkitila|yleiskalust", t):
        return True
    if re.search(r"varasto|laboratori|ulko|leikki|keittiö|rst-", t) and not re.search(LINE_WORDS.get(bclass, "$^"), t):
        return False
    words = [w for w in re.findall(r"[a-zåäö]{3,}", t) if not LINE_GENERIC.match(w)]
    if not words:
        return True
    return bool(re.search(LINE_WORDS.get(bclass, LINE_WORDS["other"]), t))


# ---------- construction notices ----------
@functools.lru_cache(maxsize=None)
def _notice_by_id(nid: str) -> dict | None:
    v = br.search({"search": "*", "filter": f"id eq '{br.odata(nid)}'", "select": P.SEL, "top": 2})
    return v[0] if v else None


def _xml_text(x: str | None) -> str:
    if not x:
        return ""
    t = re.sub(r"<[^>]+>", " ", x)
    return re.sub(r"\s+", " ", t)


def construction_texts(unit: dict, as_of: str) -> list[dict]:
    """The unit's construction notices published by as_of, with their text (title || description || eForms XML text)."""
    out = []
    for c in unit.get("construction_notices") or []:
        nid = c.get("id")
        if not nid or (c.get("date") or "9999") > as_of:
            continue
        n = _notice_by_id(nid) or {}
        if n and not P._published_by(n, as_of):
            continue
        x = C.xml_of(n) if n else None
        text = " || ".join(t for t in ((n.get("titleFi") or c.get("title") or ""), (n.get("descriptionFi") or ""), _xml_text(x)) if t)
        out.append({"id": nid, "date": c.get("date"), "title": c.get("title") or n.get("titleFi"), "url": c.get("url") or (P.notice_url(n) if n else f"hilma:{nid}"),
                    "text": text, "xml": bool(x)})
    return out


def _quote(text: str, m: re.Match, pad: int = 120) -> str:
    return re.sub(r"\s+", " ", text[max(0, m.start() - pad): m.end() + pad]).strip()


def inside_hit(texts: list[dict]) -> dict | None:
    """'kalusteineen' (or furniture stated to be in the contract) in a construction notice, in a sentence that does not exclude it."""
    for c in texts:
        for s in SENT.split(c["text"]):
            m = INSIDE_WORDS.search(s)
            if m and not NOT_INSIDE.search(s):
                return {"notice": c["id"], "date": c["date"], "url": c["url"], "quote": _quote(s, m), "rule": "inside"}
    return None


def lease_hit(texts: list[dict]) -> dict | None:
    for c in texts:
        m = LEASE_WORDS.search(c["text"])
        if m:
            return {"notice": c["id"], "date": c["date"], "url": c["url"], "quote": _quote(c["text"], m), "rule": "lease"}
    return None


# ---------- the buyer's history ----------
def _excl(exclude_procedure):
    if exclude_procedure is None or isinstance(exclude_procedure, (int, str)):
        exclude_procedure = [exclude_procedure]
    return {p for p in (P._proc(x) for x in exclude_procedure) if p}


def history(ids, as_of: str, industry: str, exclude_procedure=None, exclude_notices=()) -> list[dict]:
    """The buyer's product notices (all IDs) published by as_of, minus the outcome's procedure(s)/notices, newest first."""
    procs, skip = _excl(exclude_procedure), {str(x) for x in exclude_notices or ()}
    out = [n for n in C.own_notices(ids, as_of, industry)
           if P._proc(n.get("procedureId")) not in procs and n["id"] not in skip and not n.get("isCancelled")]
    return sorted(out, key=lambda n: n["datePublished"], reverse=True)


def _ev_notice(n: dict, **kw) -> dict:
    return dict({"notice": n.get("id"), "date": (n.get("datePublished") or "")[:10], "quote": (n.get("titleFi") or "")[:160],
                 "buyer": n.get("organisationNameFi"), "url": P.notice_url(n)}, **kw)


def predict_v3(unit: dict, as_of=None, exclude_procedure=None, exclude_notices=(), industry: str = "furniture",
               order=None, past_mode=None, with_v2: bool = True) -> dict:
    """Route v3 for one building unit as of a date (default: the unit's prediction_date). Returns
    {route, why, rule, evidence[], v2_route, coverage, as_of, steps{rule: fired?}}."""
    order = tuple(order or ORDER)
    past_mode = past_mode or PAST_MODE
    a = P._as_of_str(as_of or unit["prediction_date"])
    ad = dt.date.fromisoformat(a)
    ids = P.buyer_ids(unit)
    notes = history(ids, a, industry, exclude_procedure, exclude_notices)
    since = (ad - dt.timedelta(days=365 * br.FRAMEWORK_YEARS)).isoformat()
    cov = C.coverage_check(unit, a, industry, exclude_procedure=list(_excl(exclude_procedure)), exclude_notices=exclude_notices)
    texts = construction_texts(unit, a)
    steps: dict[str, dict | None] = {}

    # (d1) furniture inside the construction contract
    h = inside_hit(texts)
    steps["inside"] = h and {"route": "INSIDE_CONSTRUCTION_CONTRACT", "why": f"construction notice {h['notice']} puts the furniture in the contract: '{h['quote'][:160]}'",
                             "evidence": [h]}
    # (a) own active framework / DPS
    bclass = building_class(unit)
    own = [s for s in cov["systems"] if s["scope"] == "own" and covers_line(s["title"], bclass)]
    if own:
        s = sorted(own, key=lambda s: (s["kind"] != "DPS", s["end"]))[0]
        r = "DPS" if s["kind"] == "DPS" else "FRAMEWORK_CALL_OFF"
        steps["own_system"] = {"route": r, "why": f"own active {s['kind'].lower()} '{s['title'][:80]}' ({s['start']}..{s['end']})",
                               "evidence": [{"notice": s["notice_ids"][0], "url": s["url"], "quote": s["title"][:160], "end": s["end"], "holders": s["holders"][:10]}]}
    else:
        steps["own_system"] = None
    # (b) past call-offs (owner and user IDs), DPS call-offs incl. the Hansel school-furniture family 581697-2021
    awards = [n for n in notes if n.get("mainType") == "ContractAwardNotices" and n["datePublished"][:10] >= since]
    labelled = []
    for n in awards:
        lab = P.label_purchase(n, a, fetch_xml=False, industry=industry)
        labelled.append((n, lab))
    # a 'framework call-off' whose only sign is a linked parent shared with ONE other buyer is usually the same buyer under its
    # predecessor's ID (2023 wellbeing-county reform: sairaanhoitopiiri -> hyvinvointialue), i.e. the buyer's own competition
    for i, (n, lab) in enumerate(labelled):
        if lab["label"] == "FRAMEWORK_CALL_OFF" and lab["basis"].startswith("linked parent") and lab.get("other_buyers") == 1 \
                and not P.CALL_OFF_WORDS.search(n.get("titleFi") or ""):
            labelled[i] = (n, dict(lab, label="OPEN", basis=lab["basis"] + "; one other buyer only: read as own competition"))
    calloffs = [(n, lab) for n, lab in labelled if lab["label"] in ("DPS", "FRAMEWORK_CALL_OFF") and not lab["own_framework_setup"]]
    pick = None
    if past_mode == "last":
        if labelled and labelled[0][1]["label"] in ("DPS", "FRAMEWORK_CALL_OFF") and not labelled[0][1]["own_framework_setup"]:
            pick = labelled[0]
    elif calloffs:
        pick = calloffs[0]
    steps["past_calloff"] = pick and {"route": pick[1]["label"],
                                      "why": f"past {industry} call-off {pick[0]['datePublished'][:10]} went {pick[1]['label']}: {pick[0].get('titleFi', '')[:80]} ({pick[1]['basis']})",
                                      "evidence": [_ev_notice(pick[0], basis=pick[1]["basis"])] + [_ev_notice(n, basis=l["basis"]) for n, l in calloffs[:5] if n is not pick[0]]}
    # (c) joint / central framework or DPS with evidence that this buyer uses it
    jc = [s for s in cov["systems"] if s["scope"] in ("central", "joint") and s["evidence_of_use"] and covers_line(s["title"], bclass)]
    for key, kinds in (("joint_central_used", {"past_calloff"}), ("joint_central_named", {"named"})):
        used = [s for s in jc if {e["type"] for e in s["evidence_of_use"]} & kinds]
        steps[key] = None
        if used:
            s = sorted(used, key=lambda s: (s["kind"] != "DPS", s["end"]))[0]
            r = "DPS" if s["kind"] == "DPS" else "FRAMEWORK_CALL_OFF"
            e0 = next(e for e in s["evidence_of_use"] if e["type"] in kinds)
            steps[key] = {"route": r, "why": f"{s['scope']} {s['kind'].lower()} '{s['title'][:70]}' by {s['owner']} (until {s['end']}), evidence: {e0['type']} ({e0.get('why') or e0['quote'][:80]})",
                          "evidence": [{"notice": s["notice_ids"][0], "url": s["url"], "quote": s["title"][:160], "end": s["end"], "holders": s["holders"][:10]}] + s["evidence_of_use"][:5]}
    # (e) past own calls / own open purchases -> OPEN
    calls_since = (ad - dt.timedelta(days=365 * CALLS_YEARS)).isoformat() if CALLS_YEARS else ""
    calls = [n for n in notes if n.get("mainType") == "ContractNotices" and not n.get("isPlan") and not C._system_flag(n)
             and n["datePublished"][:10] >= calls_since]
    opens = [n for n, lab in labelled if lab["label"] == "OPEN"]
    if calls or opens:
        n = sorted(calls + opens, key=lambda n: n["datePublished"], reverse=True)[0]
        steps["own_calls"] = {"route": "OPEN", "why": f"own {industry} competitions before ({len(calls)} calls, {len(opens)} own awards), latest {n['datePublished'][:10]}: {n.get('titleFi', '')[:80]}",
                              "evidence": [_ev_notice(n)]}
    else:
        steps["own_calls"] = None
    # (d2) leased building / life-cycle contract
    h = lease_hit(texts)
    steps["lease"] = h and {"route": "LEASE_OR_LIFECYCLE", "why": f"construction notice {h['notice']} is a lease / life-cycle contract: '{h['quote'][:160]}'",
                            "evidence": [h]}

    out = None
    for k in order:
        if steps.get(k):
            out = dict(steps[k], rule=k); break
    if out is None:
        out = {"route": "UNKNOWN", "rule": "none", "evidence": [],
               "why": f"no own system, call-off, used/named joint or central system, own call or construction-notice reason by {len(ids)} IDs by {a}"}
    v2 = None
    if with_v2:
        v2 = P.predict_route(ids, a, list(_excl(exclude_procedure)) or None, industry=industry, exclude_notices=exclude_notices)["route"]
    return {"route": out["route"], "why": out["why"], "rule": out["rule"], "evidence": out["evidence"], "v2_route": v2,
            "coverage": {"covered": cov["covered"], "why": cov["why"],
                         "systems": [{k: s[k] for k in ("scope", "owner", "kind", "title", "start", "end", "holders", "url")} | {"evidence_of_use": [e["type"] for e in s["evidence_of_use"]]}
                                     for s in cov["systems"]]},
            "as_of": a, "steps": {k: (v["route"] if v else None) for k, v in steps.items()},
            "construction_notices_read": [{"id": c["id"], "date": c["date"], "xml": c["xml"]} for c in texts]}
