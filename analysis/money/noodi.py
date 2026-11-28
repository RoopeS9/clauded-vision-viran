"""Item 1a: list all notices of Tampere University Foundation (Y 2844561-8) since 2025-06 from Hilma, flag Noodi follow-ons."""
import json, re, sys
from hilma import search
SCR = "/tmp/claude-0/-home-user-clauded-vision-viran/7f05366f-806e-5c24-9b2c-6673cd1ca9fd/scratchpad/"
rows, skip = [], 0
while True:
    r = search({"filter": "organisationNationalRegistrationNumber eq '2844561-8' and datePublished ge 2025-06-01T00:00:00Z",
                "orderby": "datePublished asc", "top": 100, "skip": skip})
    rows += r["value"]; skip += 100
    if len(r["value"]) < 100: break
print(len(rows), "count", r.get("@odata.count"))
json.dump(rows, open(SCR+"tau_all.json", "w"), ensure_ascii=False)
for n in rows:
    print(n["id"], n["datePublished"][:10], n["mainType"][:8], n["cpvCodes"][:30], (n["titleFi"] or "")[:90])
