#!/usr/bin/env python3
"""Ground truth for the route test: which route did a furniture purchase actually go through?

Reads one Hilma award notice and labels it, using only what the notice and its linked parent say:
  DPS        a call-off under a dynamic purchasing system: the notice has the DPS flag or '(DPS)' in its title,
             or its linked parent notice is shared with notices that do (e.g. Hansel's school-furniture DPS)
  FRAMEWORK  a call-off under an existing framework: the linked parent is shared with other buyers' notices
             or is a framework notice, and no DPS sign
  OPEN       the buyer ran its own competition for this purchase (open or restricted, own call)

A buyer setting up its own framework in an open competition is OPEN for a supplier (it can bid), flagged own_framework.
The rule is frozen with the test protocol (route_test/PROTOCOL.md); never tuned on the test period.
"""
from __future__ import annotations
import functools, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buying_route as br
import hilma_cache  # noqa: F401  (retry + disk cache)

DPS_WORDS = re.compile(r"\(DPS\)|\bDPS\b|dynaami", re.I)
FW_WORDS = re.compile(r"puitejärjestely|puitesopimu|minikilpailu|kevennetty kilpailutus", re.I)
SEL = "id,datePublished,titleFi,organisationNationalRegistrationNumber,includesDynamicPurcharingSystem,includesFrameworkAgreement,mainType"


@functools.lru_cache(maxsize=None)
def parent_family(ted_id: str, as_of: str | None = None) -> tuple:
    """All notices that point to the same parent (the parent itself is often a pre-eForms TED notice).
    With as_of, only notices published by that date (no look-ahead in a backtest)."""
    until = f" and datePublished le {as_of}T23:59:59Z" if as_of else ""
    fam = br.search({"search": "*", "filter": f"(refOldNoticeTedPublicationId eq '{br.odata(ted_id)}' or tedPublicationId eq '{br.odata(ted_id)}'){until}",
                     "select": SEL, "top": 50})
    return tuple((n.get("organisationNationalRegistrationNumber"), bool(n.get("includesDynamicPurcharingSystem")),
                  bool(n.get("includesFrameworkAgreement")), n.get("titleFi") or "") for n in fam)


def label(n: dict, as_of: str | None = None) -> dict:
    title = n.get("titleFi") or ""
    own_id = n.get("organisationNationalRegistrationNumber")
    if n.get("includesDynamicPurcharingSystem") or DPS_WORDS.search(title):
        return {"route": "DPS", "basis": "DPS flag or '(DPS)' in title"}
    parents = [p for p in (n.get("linkedNotices") or "").split() if p]
    for p in parents:
        fam = parent_family(p, as_of)
        others = [f for f in fam if f[0] != own_id]
        if any(f[1] or DPS_WORDS.search(f[3]) for f in fam):
            return {"route": "DPS", "basis": f"linked parent {p} is a DPS (shared with {len(others)} other buyers' notices)", "parent": p}
        if others or any(f[2] for f in fam if f[0] != own_id):
            return {"route": "FRAMEWORK", "basis": f"linked parent {p} is shared with {len(others)} other buyers' notices", "parent": p}
    if FW_WORDS.search(title) and not n.get("includesFrameworkAgreement"):
        return {"route": "FRAMEWORK", "basis": "call-off wording in title"}
    out = {"route": "OPEN", "basis": f"own competition (procedure {n.get('procedureType')})"}
    if n.get("includesFrameworkAgreement"):
        out["own_framework"] = True
    return out
