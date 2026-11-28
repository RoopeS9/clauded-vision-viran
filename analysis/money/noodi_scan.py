"""Item 1b: scan the full XML of every Tampere University Foundation notice (2025-06 on) for Noodi / new-lab mentions."""
import json, re
from hilma import *
rows = json.load(open(SCR + "tau_all.json"))
pat = re.compile(r"noodi|research hub|new laborator|uuteen laboratorio|uuden laboratorio|new lab\b|uusi tutkimus|new research facilit", re.I)
hits = []
for n in rows:
    if n["id"].startswith("OLD"):
        x = (n["titleFi"] or "") + (n["descriptionFi"] or "")
    else:
        x = fetch_xml(n["id"])
    m = pat.findall(x)
    if m:
        hits.append((n["id"], n["datePublished"][:10], n["mainType"], n["cpvCodes"], sorted(set(s.lower() for s in m))))
for h in hits: print(h)
print(len(hits), "of", len(rows))
json.dump(hits, open(SCR + "noodi_hits.json", "w"))
