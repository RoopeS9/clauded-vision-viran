"""Harvest Hilma construction (CPV 45*) notices 2020-06..2025-10 into eval_v3/.cache/construction_"+tag+".json."""
import sys, os, json, datetime as dt
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT,"route_test"))
import hilma_cache, buying_route as br
br.load_env()
SEL=br.FIELDS+",procedureId"
out={}
d=dt.date.fromisoformat(sys.argv[1]); end=dt.date.fromisoformat(sys.argv[2]); tag=sys.argv[3]
while d<=end:
    e=min(d+dt.timedelta(days=4), end)
    skip=0
    while True:
        v=br.search({"search":"45*","searchFields":"cpvCodes","queryType":"full","select":SEL,"top":100,"skip":skip,"orderby":"datePublished asc",
          "filter":f"datePublished ge {d}T00:00:00Z and datePublished le {e}T23:59:59Z"})
        for n in v: out[n["id"]]=n
        skip+=100
        if len(v)<100: break
    print(d, len(out), flush=True)
    d=e+dt.timedelta(days=1)
json.dump(list(out.values()), open(os.path.join(ROOT,"eval_v3/.cache/construction_"+tag+".json"),"w"), ensure_ascii=False)
