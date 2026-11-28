"""Item 2 (optional): EU cut from TED. Count and stated value of contract-award notices (can-standard) and contract notices
import os
(cn-standard) in CPV 39* by year; value = notice 'total-value' (award notice: total of contract values)."""
import json, sys, time, urllib.request, collections
def ted(body):
    for i in range(5):
        try:
            req = urllib.request.Request("https://api.ted.europa.eu/v3/notices/search", data=json.dumps(body).encode(), method="POST", headers={"Content-Type": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=90))
        except Exception as e:
            err = e; time.sleep(3*(i+1))
    raise err
def pull(cpv, year, ntype, month):
    import calendar
    last = calendar.monthrange(year, month)[1]
    out, page = [], 1
    while True:
        r = ted({"query": f"classification-cpv={cpv}* AND publication-date>={year}{month:02d}01 AND publication-date<={year}{month:02d}{last} AND notice-type={ntype}",
                 "fields": ["notice-identifier", "publication-date", "total-value", "total-value-cur", "buyer-country", "notice-title"], "limit": 250, "page": page})
        out += r["notices"]
        if len(r["notices"]) < 250 or page >= 40: break
        page += 1
    return out, r.get("totalNoticeCount")
if __name__ == "__main__":
    cpv = sys.argv[1]
    res = {}
    for y in (2024, 2025):
        for nt in ("cn-standard", "can-standard"):
            rows = []
            for m in range(1, 13):
                r_, tot = pull(cpv, y, nt, m); rows += r_
                print(y, nt, m, len(r_), tot, flush=True)
            res[f"{y}_{nt}"] = rows
    json.dump(res, open(os.path.join(os.environ.get("MONEY_CACHE", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".cache")), f"ted_{cpv}.json"), "w"))
