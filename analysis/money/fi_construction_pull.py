"""Item 2b: construction (CPV 45*) call/award notices 2021-2025 per buyer, to test 'buyer had a construction notice before'."""
import json, time, calendar
from hilma import search, SCR
SEL = "id,datePublished,mainType,cpvCodes,organisationNationalRegistrationNumber,organisationNameFi,isCancelled,isPlan,titleFi"
rows = {}
for y in range(2021, 2026):
    for m in range(1, 13):
        last = calendar.monthrange(y, m)[1]; skip = 0
        while True:
            r = search({"select": SEL, "search": "45*", "searchFields": "cpvCodes", "queryType": "full", "top": 100, "skip": skip, "orderby": "datePublished asc",
                        "filter": f"datePublished ge {y}-{m:02d}-01T00:00:00Z and datePublished le {y}-{m:02d}-{last}T23:59:59Z and (mainType eq 'ContractNotices' or mainType eq 'ContractAwardNotices')"})
            for n in r["value"]: rows[n["id"]] = n
            if len(r["value"]) < 100: break
            skip += 100; time.sleep(0.25)
        print(y, m, len(rows), r.get("@odata.count"), flush=True); time.sleep(0.25)
json.dump(list(rows.values()), open(SCR + "fi_construction_raw.json", "w"), ensure_ascii=False)
