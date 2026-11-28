"""Coverage: share of CPV 39 calls with an earlier same-buyer whole-building construction notice that ST01 would flag, and the lead. Run from dataset folder."""
import sys,os,json,statistics,collections
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from st01_lib import *
def titlematch(ttl,ft):
    st=stems(ttl); ds=distinct(st); sh=st&stems(ft)
    return len(sh)>=3 or (len(sh)>=2 and bool(sh&ds)) or (len(sh&ds)>=1 and len(ds)>=1 and max(len(w) for w in sh&ds)>=6)
byb=collections.defaultdict(list)
for x in bld: byb[bkey(x[3])].append(x)
calls=[]   # one per tender with a CPV 39 division and no CPV 45
for tid,cc,d,b,ttl,txt,cpvs in rows:
    cp=[x for x in (cpvs or []) if x]
    if any(x.startswith('45') for x in cp) or not any(x.startswith('39') for x in cp): continue
    calls.append((tid,cc,d,b,ttl))
def flag(call,eligible_only,maxlag=1100):
    tid,cc,d,b,ttl=call; L=[]
    for x in byb[bkey(b)]:
        if eligible_only and (x[5]=='unclear' or re.search(LOW,x[4])): continue
        lag=(d-x[2]).days
        if 20<=lag<=maxlag and titlematch(x[4],ttl): L.append(lag)
    return L
def summ(cs,eligible_only):
    F=[flag(x,eligible_only) for x in cs]; fl=[f for f in F if f]
    return {'cpv39_calls':len(cs),'flagged':len(fl),'share':round(len(fl)/len(cs),4) if cs else None,
            'median_lead_days_earliest_flag':statistics.median(max(f) for f in fl) if fl else None,
            'median_lead_months_earliest_flag':round(statistics.median(max(f) for f in fl)/30.4375,1) if fl else None,
            'median_lead_months_nearest_flag':round(statistics.median(min(f) for f in fl)/30.4375,1) if fl else None,
            'iqr_months_earliest':[round(v/30.4375,1) for v in statistics.quantiles([max(f) for f in fl],n=4)[::2]] if len(fl)>3 else None}
R={'definition':'CPV 39 tenders (no CPV 45 in same tender), same-buyer (matcher_v3) whole-building construction tender 20-1100 days earlier with title-stem match (matcher_v2)'}
R['eligible_rule(ST01 as scored)']=summ(calls,True); R['any_whole_building']=summ(calls,False)
for y in (2024,2025,2026):
    R[f'calls_{y}_eligible']=summ([x for x in calls if x[2].year==y],True)
R['calls_<=2024_eligible']=summ([x for x in calls if x[2].year<=2024],True)
# calls by country for 2026 (TED-dense) 
R['by_country_top']={}
for cc,n in collections.Counter(x[1] for x in calls).most_common(8): R['by_country_top'][cc]=summ([x for x in calls if x[1]==cc],True)
# project-like calls: title shares a distinctive (<0.3% of titles) >=6 char stem with some same-buyer building notice is what flag does; denominator proxy: calls whose title names a place/building
BLD=r"school|skole|skola|koulu|kindergarten|daycare|päiväkoti|barnehage|ecole|école|escola|escuela|scuola|schule|krankenhaus|hospital|sairaala|sykehus|library|bibliot|bibliotek|museum|fire station|feuerwehr|palokunta|neubau|nybygg|uudis|new build|building|rakennus|byggn|bygning|gebäude|edific|edifíc|bâtiment|batiment|campus|college|collège|gymnas|lukio|university|universit"
R['building_named_calls_eligible']=summ([x for x in calls if re.search(BLD,x[4])],True)
json.dump(R,open(os.path.join(HERE,'results','st01_coverage.json'),'w'),indent=1); print(json.dumps(R,indent=1))
