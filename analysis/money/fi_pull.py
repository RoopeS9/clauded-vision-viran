"""Item 2a: pull every Hilma notice 2024-2025 whose CPV list contains one of the fit-out prefixes. Saves rows to scratch."""
import json, sys, time, calendar
from hilma import search, SCR
SEL = ("id,noticeNumber,contractFolderId,datePublished,mainType,type,titleFi,titleEn,cpvCodes,organisationNameFi,organisationNationalRegistrationNumber,"
       "includesFrameworkAgreement,includesDynamicPurcharingSystem,isPlan,isCancelled,isCorrigendum,procedureType,estimatedValue,currency,"
       "overallMaximumFrameworkContractsAmount,overallApproximateFrameworkContractsAmount,noticeResultTotalAmount,noticeResultTotalAmountCurrency,"
       "descriptionFi,isNationalProcurement,isEuProcurement,winnerOrganisations,procedureId")
PREFIX = ["39", "30", "32", "38", "33", "44", "37"]
Q = " OR ".join(f"{p}*" for p in PREFIX)
rows = {}
for y in (2024, 2025):
    for m in range(1, 13):
        last = calendar.monthrange(y, m)[1]
        skip = 0
        while True:
            r = search({"select": SEL, "search": Q, "searchFields": "cpvCodes", "queryType": "full", "top": 100, "skip": skip, "orderby": "datePublished asc",
                        "filter": f"datePublished ge {y}-{m:02d}-01T00:00:00Z and datePublished le {y}-{m:02d}-{last}T23:59:59Z"})
            for n in r["value"]: rows[n["id"]] = n
            if len(r["value"]) < 100: break
            skip += 100; time.sleep(0.3)
        print(y, m, len(rows), r.get("@odata.count"), flush=True)
        time.sleep(0.3)
json.dump(list(rows.values()), open(SCR + "fi_fitout_raw.json", "w"), ensure_ascii=False)
