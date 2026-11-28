#!/usr/bin/env python3
"""Building level: connect each held-out construction project to a furniture route, and check it.

For each held-out building: predict the route as of the case's made_as_of date (route_predict v2, owner + user IDs),
then find what actually happened (the matched call or award, labelled by label_route; otherwise any loose-furniture
award by the same IDs after made_as_of whose title names the building). Worked check, not a score: these cases were
studied by hand. Writes route_test/buildings.md.
"""
from __future__ import annotations
import datetime as dt, glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import buying_route as br
import hilma_cache  # noqa: F401
from label_route import label
from route_predict import predict, loose_furniture, SEL

# Users that differ from the owner (the organisation that runs the building and may buy its furniture). Add as verified.
USERS = {"t4_vanha_vaasan_sairaala": ["0244688-2"]}  # Vanhan Vaasan sairaala (the hospital); owner Senaatti-kiinteistöt
STOP = {"koulu", "koulun", "uusi", "uuden", "talo", "talon", "kaupunki", "kunta", "ja", "the", "new", "building", "school", "library", "incl"}


def words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-zåäö]{5,}", (s or "").lower()) if w not in STOP}


def find(ids, title, date):
    for bid in ids:
        for n in br.search({"search": "*", "select": SEL, "top": 50,
                            "filter": f"organisationNationalRegistrationNumber eq '{bid}' and datePublished ge {date}T00:00:00Z and datePublished le {date}T23:59:59Z"}):
            if (n.get("titleFi") or "").strip()[:40] == (title or "").strip()[:40]:
                return n
    return None


def main() -> int:
    br.load_env()
    sc = {c["id"]: c for f in ("cases/heldout/score.json", "cases/heldout/r2/score.json") for c in json.load(open(os.path.join(ROOT, f)))["cases"]}
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "cases/heldout/raw/*.json")) + glob.glob(os.path.join(ROOT, "cases/heldout/r2/raw/*.json"))):
        cid = os.path.basename(f)[:-5]; raw = json.load(open(f)); c = sc.get(cid)
        if not c or not raw.get("buyer_business_id"):
            continue
        ids = [raw["buyer_business_id"]] + USERS.get(cid, [])
        as_of = dt.date.fromisoformat(c["made_as_of"])
        p = predict(ids, as_of)
        actual, basis, url = "none visible", "", ""
        d = c.get("call_date") or c.get("award_only_date")
        n = find(ids, c.get("match_title"), d) if d and c.get("match_title") else None
        if n is None and not d:
            key = words(c["project"])
            for bid in ids:
                for m in br.search({"search": "39*", "searchFields": "cpvCodes", "queryType": "full", "select": SEL, "top": 100,
                                    "filter": f"organisationNationalRegistrationNumber eq '{bid}' and mainType eq 'ContractAwardNotices' and datePublished ge {as_of}T00:00:00Z"}):
                    if loose_furniture(m) and key & words(m.get("titleFi")):
                        n = m; break
                if n: break
        if n is not None:
            lab = label(n) if n.get("mainType") == "ContractAwardNotices" else (
                {"route": "DPS", "basis": "DPS flag"} if n.get("includesDynamicPurcharingSystem") else {"route": "OPEN", "basis": "own call notice"})
            actual, basis = lab["route"], lab["basis"]
            url = f"https://www.hankintailmoitukset.fi/fi/public/procedure/{n.get('procedureId')}/enotice/{n['id'].split('-')[-1]}/"
        rows.append((cid, c["project"][:45], ids, as_of.isoformat(), p["v1"], p["v2"], actual, basis, url, p["why"]))
        print(cid, p["v1"], p["v2"], actual, flush=True)
    vis = [r for r in rows if r[6] != "none visible"]
    md = ["# Building level: construction project to furniture route", "",
          "Worked check on the held-out buildings, not a score (they were studied by hand). Prediction as of each case's `made_as_of`, "
          "with the owner's and, where verified, the user's business ID.", "",
          f"Visible purchases: {len(vis)} of {len(rows)}. v1 right on {sum(r[4]==r[6] for r in vis)}, v2 right on {sum(r[5]==r[6] for r in vis)}.", "",
          "| Building | As of | v1 | v2 | Actual | Basis | v2 because |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        act = f"[{r[6]}]({r[8]})" if r[8] else r[6]
        md.append(f"| {r[1]} | {r[3]} | {r[4]} | {r[5]} | {act} | {r[7][:50]} | {r[9][:90]} |")
    open(os.path.join(HERE, "buildings.md"), "w").write("\n".join(md) + "\n"); print("\n".join(md[:6])); return 0


if __name__ == "__main__":
    sys.exit(main())
