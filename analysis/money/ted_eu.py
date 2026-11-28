"""Item 2 (optional): EU cut from TED. Count and stated value of contract-award notices (can-standard) and contract notices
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
def pull(cpv, year, ntype):
    out, page = [], 1
    while True:
        r = ted({"query": f"classification-cpv={cpv}* AND publication-date>={year}0101 AND publication-date<={year}1231 AND notice-type={ntype}",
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
            rows, tot = pull(cpv, y, nt)
            res[f"{y}_{nt}"] = rows
            print(y, nt, len(rows), tot, flush=True)
    json.dump(res, open(f"/tmp/claude-0/-home-user-clauded-vision-viran/7f05366f-806e-5c24-9b2c-6673cd1ca9fd/scratchpad/ted_{cpv}.json", "w"))
