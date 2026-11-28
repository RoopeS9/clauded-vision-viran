"""Item 1a: list all notices of Tampere University Foundation (Y 2844561-8) since 2025-06 from Hilma, flag Noodi follow-ons."""
import os
import json, re, sys
from hilma import search
SCR = os.environ.get("MONEY_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")) + "/"; os.makedirs(SCR, exist_ok=True)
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
