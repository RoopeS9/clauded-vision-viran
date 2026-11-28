"""Item 2.1: Noodi / Research Hub follow-on tenders from Hilma."""
import json, re
from hilma import search
out = {}
for nm in ["Tampereen yliopisto", "Tampereen korkeakoulusäätiö", "Tampere University"]:
    r = search({"search": f'"{nm}"', "searchFields": "organisationNameFi", "queryType": "full",
                "filter": "datePublished ge 2025-09-01T00:00:00Z", "orderby": "datePublished asc"})
    for n in r["value"]:
        out[n["id"]] = n
rows = sorted(out.values(), key=lambda n: n["datePublished"])
json.dump(rows, open("/tmp/claude-0/-home-user-clauded-vision-viran/7f05366f-806e-5c24-9b2c-6673cd1ca9fd/scratchpad/tau_raw.json","w"), ensure_ascii=False)
for n in rows:
    print(n["id"], n["noticeNumber"], n["datePublished"][:10], n["mainType"][:8], n["organisationNameFi"][:22], n["cpvCodes"], (n["titleFi"] or "")[:80])
