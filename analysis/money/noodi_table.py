"""Item 1c: parse the 23 Noodi / new-lab notices -> table (id, date, type, title, CPV, value(s), bids, deadline). Writes noodi_notices.json."""
import json, re
from hilma import *
rows = {n["id"]: n for n in json.load(open(SCR + "tau_all.json"))}
hits = json.load(open(SCR + "noodi_hits.json"))
out = []
for h in hits:
    nid = h[0]; n = rows[nid]
    rec = {"id": nid, "date": h[1], "type": "award" if "Award" in h[2] else "call", "cpv": h[3], "matched": h[4]}
    if nid.startswith("OLD"):
        rec["title"] = n["titleFi"]; rec["legacy"] = True
        rec["ctx"] = re.findall(r".{150}new lab.{150}", (n["descriptionFi"] or ""), re.S)[:1]
        out.append(rec); continue
    x = fetch_xml(nid); p = parse(nid)
    rec["title"] = p["title"]
    rec["contract_folder"] = re.search(r"ContractFolderID>([^<]+)", x).group(1)
    rec["lots"] = len(p["lots"])
    rec["award_total"] = p["notice_results"][0][0] if p["notice_results"] else None
    rec["lot_awards"] = [v[0] for v in p["tender_amounts"].values() if v]
    rec["bids"] = [(r["lot"], r["bids"], list(r["stats"])) for r in p.get("results", [])]
    rec["deadline"] = p["end_dates"][:1]
    # structured or free-text estimate
    desc = " ".join(re.findall(r"<cbc:Description[^>]*>([^<]*)", x))
    rec["est_text"] = re.findall(r"[^.]*(?:EUR|€|euro|euroa)[^.]*\.", desc)[:3]
    ctx = [m for m in re.findall(r".{120}(?:noodi|new laborator).{120}", x, re.I | re.S)[:1]]
    rec["ctx"] = [c.replace("\n", " ") for c in ctx]
    out.append(rec)
json.dump(out, open("noodi_notices.json", "w"), ensure_ascii=False, indent=1)
for r in out:
    print(r["id"], r["date"], r["type"], (r.get("title") or "")[:60], "|", r["cpv"], "| total", r.get("award_total"), r.get("lot_awards"), "| bids", [b[1] for b in r.get("bids", [])], "| est", [e.strip()[:160] for e in r.get("est_text", [])][:2])
