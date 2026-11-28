#!/usr/bin/env python3
"""Coverage check (eval_v3/PROTOCOL.md, "Coverage check", frozen with v3): which frameworks / DPSs cover this buyer, this
product and this date, and is there evidence that the buyer uses them?

  coverage_check(unit, as_of=None, industry="furniture", exclude_procedure=None, exclude_notices=())
      -> {"covered": "yes" | "possible" | "no", "as_of", "systems": [...], "why"}

A *system* is one framework or DPS procedure (its contract notice(s), award notice(s), extension notices), grouped by procedure
id (eForms) or by owner + same title within 3 years (pre-eForms OLD-* notices, procedureId 0). Kept when it is the product
(pipeline.product_match), not cancelled (a KESKEYTYS notice without a later award), and ACTIVE: start <= as_of + 365 days and
end >= as_of (the same window as route v2's own-system step). The period comes from the eForms XML (cac:PlannedPeriod, the
latest end among the group's notices published by as_of), else the years in the title, else publication + 4 years
(buying_route.period). Only notices published by as_of are read (query filter AND result filter).

Scopes:
  own      the buyer's (owner or user ID) own framework/DPS notices
  central  notices by a central / regional purchasing body (CENTRAL_IDS: Hansel, KL-Kuntahankinnat, Sarastia, Tuomi Logistiikka,
           Monetra, Sansia)
  joint    another organisation's framework/DPS whose description names the buyer's town and whose eForms XML lists the buyer
           as a contracting party (or whose text names the buyer)

Evidence of use (per system), any of:
  own          the system is the buyer's own
  named        the buyer's business ID is a contracting party in the system's eForms XML (cac:ContractingParty -> ORG -> CompanyID),
               or the buyer's name / business ID appears in a pre-eForms notice's description
  past_calloff the buyer (any ID) published a product award by as_of whose linked parent family (pipeline.resolve_parent) contains
               one of the system's notices / TED ids, or whose title contains the system's distinctive title (Hansel call-offs are
               titled "<buyer> - Päiväkoti- ja koulukalusteet 2021–2025 (DPS) - ...")

covered = "yes" if an active system has evidence of use, "possible" if active systems exist but none has evidence, "no" if none.
Central systems are open to every public buyer in principle (Hansel customers etc.), so they are always listed; without
evidence they only make coverage "possible".
"""
from __future__ import annotations

import datetime as dt
import functools
import re

from eval_v3 import pipeline as P

br = P.br

CENTRAL_IDS = {
    "0988084-1": "Hansel Oy",
    "2159215-6": "KL-Kuntahankinnat Oy",
    "2360731-5": "Sarastia Oy",
    "2722581-6": "Tuomi Logistiikka Oy",
    "2454638-2": "Monetra Oulu Oy",
    "2930159-5": "Monetra Oy",
    "2930116-5": "Monetra Keski-Suomi Oy",
    "2364760-8": "Sansia Oy",
}
CENTRAL_NAMES = re.compile(r"hansel|kuntahankinnat|sarastia|tuomi logistiikka|monetra|sansia", re.I)
CANCEL = re.compile(r"keskeytys|peruutus|hankinta keskeytetään|cancel", re.I)
TODAY = "2026-11-28"
GROUP_DAYS = 3 * 365


def _d(s) -> dt.date:
    return dt.date.fromisoformat(str(s)[:10])


def _system_flag(n: dict) -> bool:
    return bool(n.get("includesFrameworkAgreement") or n.get("includesDynamicPurcharingSystem"))


def _norm_title(t: str) -> str:
    t = re.sub(r"^(keskeytysilmoitus|jälki-ilmoitus|korjausilmoitus|tietopyyntö)\s*:?\s*", "", (t or "").strip(), flags=re.I)
    t = re.sub(r"\s+", " ", t).strip(" -:")
    return t


def _distinctive(title: str) -> str | None:
    """The part of a system title that a call-off would repeat: e.g. 'Päiväkoti- ja koulukalusteet 2021–2025' from
    'Päiväkoti- ja koulukalusteet 2021–2025 (DPS)'. None when too short to be distinctive."""
    t = _norm_title(title)
    t = re.sub(r"\(dps\)|\bdps\b|,?\s*puitejärjestely|,?\s*puitesopimus", "", t, flags=re.I).strip(" -,:")
    t = re.split(r'["”]', t)[1] if t.count('"') >= 2 else t
    return t.lower() if len(t) >= 18 and re.search(r"20\d\d", t) else None


# ---------- eForms XML helpers ----------
def xml_of(n: dict) -> str | None:
    if not str(n.get("id") or "").startswith("EF-"):
        return None
    return P.fetch_notice_xml(n.get("noticeId") or str(n["id"]).split("-")[-1])


def xml_buyers(x: str | None) -> set[str]:
    """Business IDs of the contracting parties (buyers) in an eForms notice: cac:ContractingParty//cac:PartyIdentification/cbc:ID
    (ORG-xxxx) resolved through efac:Organization/efac:Company (PartyIdentification -> PartyLegalEntity/CompanyID). Winners and
    review bodies are organisations too, but not contracting parties, so they are not returned."""
    if not x:
        return set()
    refs = set()
    for m in re.finditer(r"<cac:ContractingParty>(.*?)</cac:ContractingParty>", x, re.S):
        refs |= set(re.findall(r'<cbc:ID schemeName="organization">(ORG-\d+)</cbc:ID>', m.group(1)))
    out = set()
    for m in re.finditer(r"<efac:Organization>(.*?)</efac:Organization>", x, re.S):
        b = m.group(1)
        oid = re.search(r'<cac:PartyIdentification>\s*<cbc:ID schemeName="organization">(ORG-\d+)</cbc:ID>', b)
        cid = re.search(r"<cbc:CompanyID[^>]*>([^<]+)</cbc:CompanyID>", b)
        if oid and cid and oid.group(1) in refs:
            out.add(re.sub(r"\s+", "", cid.group(1)))
    return out


def xml_period(x: str | None) -> tuple[str | None, str | None, str | None]:
    """(start, end, basis) from cac:PlannedPeriod blocks: the latest EndDate (and earliest StartDate); else StartDate +
    DurationMeasure. None when the XML states no period."""
    if not x:
        return None, None, None
    starts, ends = [], []
    for m in re.finditer(r"<cac:PlannedPeriod>(.*?)</cac:PlannedPeriod>", x, re.S):
        b = m.group(1)
        s = re.search(r"<cbc:StartDate>(\d{4}-\d\d-\d\d)", b)
        e = re.search(r"<cbc:EndDate>(\d{4}-\d\d-\d\d)", b)
        du = re.search(r'<cbc:DurationMeasure unitCode="(\w+)">(\d+)', b)
        if s:
            starts.append(s.group(1))
        if e:
            ends.append(e.group(1))
        elif du and s:
            k = int(du.group(2))
            days = {"DAY": k, "WEEK": 7 * k, "MONTH": round(30.4375 * k), "YEAR": 365 * k}.get(du.group(1))
            if days:
                ends.append((_d(s.group(1)) + dt.timedelta(days=days)).isoformat())
    if not ends:
        return None, None, None
    return (min(starts) if starts else None), max(ends), "eForms cac:PlannedPeriod"


# ---------- notice pools ----------
@functools.lru_cache(maxsize=None)
def _central_pool(industry: str) -> tuple:
    """All product notices with the framework or DPS flag by the central bodies, published up to TODAY (filtered by as_of later,
    on the result: no look-ahead)."""
    out = []
    for cid in CENTRAL_IDS:
        out += [n for n in P.buyer_notices(cid, TODAY, industry) if _system_flag(n) or CANCEL.search(n.get("titleFi") or "")]
    return tuple(out)


def central_notices(as_of: str, industry: str = "furniture") -> list[dict]:
    return [n for n in _central_pool(industry) if P._published_by(n, as_of) and P.product_match(n, industry)]


def own_notices(ids, as_of: str, industry: str = "furniture") -> list[dict]:
    out, seen = [], set()
    for bid in ids:
        for n in P.buyer_notices(bid, as_of, industry):
            if n["id"] not in seen and P.product_match(n, industry):
                seen.add(n["id"]); out.append(n)
    return out


def _town(name: str) -> str | None:
    w = (name or "").split()
    if not w:
        return None
    t = re.sub(r"(n|in|en)$", "", w[0]) if len(w[0]) > 6 else w[0]
    return t if len(t) >= 4 else None


@functools.lru_cache(maxsize=None)
def _joint_candidates(town: str, as_of: str, industry: str) -> tuple:
    q = " OR ".join(f"{c}*" for c in P.industry_match(industry)["cpv_prefixes"])
    v = br.search({"search": f"{br.word_query(town)} AND ({q})", "searchFields": "descriptionFi,cpvCodes", "queryType": "full",
                   "select": P.SEL, "orderby": "datePublished desc", "top": 100,
                   "filter": f"(includesFrameworkAgreement eq true or includesDynamicPurcharingSystem eq true) and "
                             f"datePublished le {as_of}T23:59:59Z and isCancelled eq false"})
    return tuple(n for n in v if P._published_by(n, as_of))


def joint_notices(ids, names, as_of: str, industry: str = "furniture") -> list[dict]:
    out, seen = [], set()
    for nm in names or []:
        t = _town(nm)
        if not t:
            continue
        for n in _joint_candidates(t, as_of, industry):
            bid = n.get("organisationNationalRegistrationNumber")
            if bid in ids or bid in CENTRAL_IDS or n["id"] in seen or not P.product_match(n, industry):
                continue
            seen.add(n["id"]); out.append(n)
    return out


# ---------- systems ----------
def group_systems(notes: list[dict]) -> list[list[dict]]:
    """Group framework/DPS notices into systems: same procedureId (eForms), else same owner + same title (Jaccard >= 0.5 on
    the normalised title) within 3 years of the group's first notice."""
    groups: list[list[dict]] = []
    byproc: dict[int, list[dict]] = {}
    for n in sorted(notes, key=lambda n: n["datePublished"]):
        p = P._proc(n.get("procedureId"))
        if p and p in byproc:
            byproc[p].append(n); continue
        hit = None
        for g in groups:
            g0 = g[0]
            if g0.get("organisationNationalRegistrationNumber") != n.get("organisationNationalRegistrationNumber"):
                continue
            if (_d(n["datePublished"]) - _d(g0["datePublished"])).days > GROUP_DAYS:
                continue
            gp = {P._proc(x.get("procedureId")) for x in g} - {None}
            if p and gp and p not in gp:
                continue  # different eForms procedures are different systems (e.g. a cancelled call and its re-run)
            if P._same_title(_norm_title(n.get("titleFi")), _norm_title(g0.get("titleFi"))):
                hit = g; break
        if hit is None:
            hit = []; groups.append(hit)
        hit.append(n)
        if p:
            byproc[p] = hit
    return groups


def describe_system(g: list[dict], scope: str, as_of: str) -> dict:
    """One system as of a date: owner, kind, title, period (start/end + basis), holders, TED ids, notices, cancelled."""
    g = sorted(g, key=lambda n: n["datePublished"])
    main = next((n for n in g if not CANCEL.search(n.get("titleFi") or "")), g[0])
    kind = "DPS" if any(n.get("includesDynamicPurcharingSystem") or P.DPS_WORDS.search(n.get("titleFi") or "") for n in g) else "FRAMEWORK"
    starts, ends, basis = [], [], None
    for n in g:
        s, e, b = xml_period(xml_of(n))
        if e:
            ends.append(e); basis = b
            if s:
                starts.append(s)
    if not ends:
        a, b, bs = br.period(main)
        starts, ends, basis = [a.isoformat()], [b.isoformat()], bs
    first_pub = g[0]["datePublished"][:10]
    start = min(starts + [first_pub])
    end = max(ends)
    awards = [n for n in g if n.get("mainType") == "ContractAwardNotices" and not CANCEL.search(n.get("titleFi") or "")]
    cancelled = any(CANCEL.search(n.get("titleFi") or "") for n in g) and not awards
    holders = []
    for n in awards:
        for w in re.split(r"\s*[;|]\s*|,\s(?=[A-ZÅÄÖ])", str(n.get("winnerOrganisations") or "")):
            w = w.strip()
            if w and w not in holders:
                holders.append(w)
    teds = set()
    for n in g:
        for k in ("tedPublicationId", "refOldNoticeTedPublicationId"):
            if P._ted(n.get(k)):
                teds.add(n[k])
        teds |= set(P.parent_ids(n))
    named = set()
    for n in g:
        named |= xml_buyers(xml_of(n))
    return {"scope": scope, "owner": main.get("organisationNameFi"), "owner_id": main.get("organisationNationalRegistrationNumber"),
            "kind": kind, "title": _norm_title(main.get("titleFi")), "start": start, "end": end, "period_basis": basis,
            "holders": holders[:20], "ted_ids": sorted(teds), "notice_ids": [n["id"] for n in g], "named_buyer_ids": sorted(named),
            "cancelled": cancelled, "url": P.notice_url(main), "first_published": first_pub,
            "description": " ".join((n.get("descriptionFi") or "") for n in g)[:4000]}


def is_active(s: dict, as_of: str) -> bool:
    a = _d(as_of)
    return not s["cancelled"] and _d(s["start"]) <= a + dt.timedelta(days=365) and _d(s["end"]) >= a


def buyer_awards(ids, as_of: str, industry: str = "furniture", exclude_procedure=None, exclude_notices=()) -> list[dict]:
    """The buyer's product award notices published by as_of (all IDs), minus the outcome's own procedure(s) / notices."""
    procs = {p for p in (P._proc(x) for x in (exclude_procedure if isinstance(exclude_procedure, (list, tuple, set)) else [exclude_procedure])) if p}
    skip = {str(x) for x in exclude_notices or ()}
    return [n for n in own_notices(ids, as_of, industry) if n.get("mainType") == "ContractAwardNotices"
            and P._proc(n.get("procedureId")) not in procs and n["id"] not in skip]


def evidence_of_use(s: dict, ids, names, awards: list[dict], as_of: str) -> list[dict]:
    ev = []
    if s["scope"] == "own":
        ev.append({"type": "own", "quote": f"the buyer's own {s['kind'].lower()}: {s['title'][:100]}", "url": s["url"]})
    hit = sorted(set(ids) & set(s["named_buyer_ids"]))
    if hit:
        ev.append({"type": "named", "quote": f"buyer {', '.join(hit)} is a contracting party in the eForms XML of {s['notice_ids'][0]}", "url": s["url"]})
    else:
        txt = s.get("description") or ""
        stems = list(ids) + [x[:max(8, len(x) - 3)] for x in names or [] if x]   # 'Tampereen kaupunki' ~ 'Tampereen kaupungin'
        nm = [x for x in stems if x and len(x) >= 8 and x.lower() in txt.lower()]
        if nm:
            ev.append({"type": "named", "quote": f"the notice text names {nm[0]}", "url": s["url"]})
    dist = _distinctive(s["title"])
    for n in awards:
        t = (n.get("titleFi") or "").lower()
        par = set(P.parent_ids(n))
        why = None
        if par & set(s["ted_ids"]):
            why = f"linked parent {sorted(par & set(s['ted_ids']))[0]} belongs to the system"
        elif dist and dist in t:
            why = f"title repeats the system name '{dist}'"
        else:
            for p in par:
                fam = P.parent_family(p, as_of)
                if {f.get("id") for f in fam} & set(s["notice_ids"]) or {f.get("tedPublicationId") for f in fam} & set(s["ted_ids"]):
                    why = f"linked parent {p}'s family contains the system's notices"; break
        if why:
            ev.append({"type": "past_calloff", "notice": n["id"], "date": n["datePublished"][:10], "quote": (n.get("titleFi") or "")[:140],
                       "url": P.notice_url(n), "why": why})
    return ev


def own_setup(n: dict, as_of: str, industry: str = "furniture") -> bool:
    """A flagged notice of the buyer's that sets up its OWN framework/DPS, not a call-off under someone else's system (a Hansel
    DPS call-off award carries the DPS flag too): pipeline.classify_notice says framework_setup."""
    return P.classify_notice(n, industry=industry, as_of=as_of)["kind"] == "framework_setup"


def merge_same(systems: list[dict]) -> list[dict]:
    """One row per system: an extension notice ('... "Päiväkoti- ja koulukalusteet 2021–2025" ... voimassaolon jatkaminen') is
    a separate procedure of the same DPS. Same owner + same distinctive name -> merged (latest end, union of evidence)."""
    out: list[dict] = []
    for s in systems:
        key = (s["owner_id"], _distinctive(s["title"]) or s["title"].lower())
        hit = next((o for o in out if (o["owner_id"], _distinctive(o["title"]) or o["title"].lower()) == key), None)
        if hit is None:
            out.append(s); continue
        hit["end"] = max(hit["end"], s["end"]); hit["start"] = min(hit["start"], s["start"])
        hit["notice_ids"] += [i for i in s["notice_ids"] if i not in hit["notice_ids"]]
        hit["holders"] += [h for h in s["holders"] if h not in hit["holders"]]
        seen = {(e["type"], e.get("notice")) for e in hit["evidence_of_use"]}
        hit["evidence_of_use"] += [e for e in s["evidence_of_use"] if (e["type"], e.get("notice")) not in seen]
    return out


def coverage_check(unit: dict, as_of=None, industry: str = "furniture", exclude_procedure=None, exclude_notices=()) -> dict:
    a = P._as_of_str(as_of or unit.get("prediction_date"))
    ids = P.buyer_ids(unit)
    names = list(unit.get("buyer_names") or [])
    own = [n for n in own_notices(ids, a, industry) if _system_flag(n)]
    procs = {p for p in (P._proc(x) for x in (exclude_procedure if isinstance(exclude_procedure, (list, tuple, set)) else [exclude_procedure])) if p}
    skip = {str(x) for x in exclude_notices or ()}
    own = [n for n in own if P._proc(n.get("procedureId")) not in procs and n["id"] not in skip and own_setup(n, a, industry)]
    systems = [describe_system(g, "own", a) for g in group_systems(own)]
    systems += [describe_system(g, "central", a) for g in group_systems(central_notices(a, industry))]
    systems += [describe_system(g, "joint", a) for g in group_systems(joint_notices(set(ids), names, a, industry))]
    awards = buyer_awards(ids, a, industry, list(procs), skip)
    out = []
    for s in systems:
        if not is_active(s, a):
            continue
        s["evidence_of_use"] = evidence_of_use(s, ids, names, awards, a)
        if s["scope"] == "joint" and not s["evidence_of_use"]:
            continue  # a joint system that neither names nor was used by the buyer is not about this buyer
        s.pop("description", None)
        out.append(s)
    out = merge_same(out)
    out.sort(key=lambda s: ({"own": 0, "joint": 1, "central": 2}[s["scope"]], not s["evidence_of_use"], s["end"]))
    used = [s for s in out if s["evidence_of_use"]]
    covered = "yes" if used else "possible" if out else "no"
    why = (f"{len(used)} active system(s) with evidence of use, e.g. {used[0]['owner']}: {used[0]['title'][:70]} (until {used[0]['end']})" if used
           else f"{len(out)} active system(s) the buyer could use, no evidence it does" if out else "no active framework or DPS for this product")
    return {"covered": covered, "as_of": a, "why": why, "systems": out, "buyer_ids": ids}
