"""ST02 calibration proxy. Run from the dataset folder.
Planned completion proxy E = latest contract_end over a construction tender's lots (or contract_start+duration, or ted_fields duration_end).
Outcome = first same-project CPV 39 call (matcher_v3) relative to E, in months (negative = call BEFORE completion)."""
import sys,os,json,statistics,collections,datetime as dt,re
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from st01_lib import *
END=c.sql("select max(published_at)::date from 'data/notices.parquet'").fetchall()[0][0]
lot=c.sql("""select tender_id, max(coalesce(l.contract_end, l.contract_start + cast(l.contract_duration_days as int))) from
 (select tender_id, unnest(lots) l from 'data/notices.parquet' where lots is not null) group by 1""").fetchall()
tf=c.sql("select tender_id, ted_fields from 'data/notices.parquet' where ted_fields like '%duration_end%'").fetchall()
E={r[0]:r[1] for r in lot if r[1]}; src={k:'lot' for k in E}
for tid,t in tf:
    try: v=[dt.date.fromisoformat(s[:10]) for s in json.loads(t).get('duration_end',[])]
    except Exception: continue
    if v and (tid not in E or max(v)>E[tid]): E[tid]=max(v); src[tid]='ted_duration_end'
FW=re.compile(r"rammeavtale|framework|rahmenvertrag|accord.cadre|ramavtal|puitesopimus|raamsopimus|dynamic purchasing|vegvedlikehold|maintenance|underhåll|kunnossapito|unterhalt")
WHOLE_TXT=('4521','45453','45454')
cands=[]
for tid,cc,d,b,ttl,txt,cpvs in rows:
    cp=[x for x in (cpvs or []) if x]
    if not any(x.startswith('45') for x in cp) or tid not in E: continue
    whole=any(x.startswith(WHOLE_TXT) for x in cp)
    if FW.search(ttl): continue                 # frameworks / maintenance are not a project with a completion date
    if E[tid]<d+dt.timedelta(days=30): pass
    cands.append(((tid,cc,d,b,ttl,cls(txt,cp)),E[tid],whole))
def months(days): return round(days/30.4375,1)
def stat(v):
    if len(v)<4: return {'n':len(v),'values_months':sorted(months(x) for x in v)}
    q=lambda p: months(sorted(v)[int(round((len(v)-1)*p))])
    return {'n':len(v),'p10':q(.1),'p25':q(.25),'median':months(statistics.median(v)),'p75':q(.75),'p90':q(.9)}
pairs=[]
for x,Ed,whole in cands:
    m=[mm for mm in matches(x) if '39' in mm[1]]
    if m:
        fd=x[2]+dt.timedelta(days=min(m)[0]); pairs.append({'country':x[1],'construction_notice':str(x[2]),'completion_proxy':str(Ed),'src':src[x[0]],'first_cpv39_call':str(fd),
          'rel_days':(fd-Ed).days,'whole_building':whole,'title':x[4][:60],'ft':min(m)[2][:60]})
SPLIT=dt.date(2026,3,31)
def sub(f): return [p['rel_days'] for p in pairs if f(p)]
R={'dataset_end':str(END),'n_construction_with_completion_proxy':len(cands),'n_with_cpv39_followup':len(pairs),
   'all':stat(sub(lambda p:True)),'whole_building':stat(sub(lambda p:p['whole_building'])),
   'train_notice<=2026-03-31':stat(sub(lambda p:p['construction_notice']<=str(SPLIT))),
   'test_notice>2026-03-31':stat(sub(lambda p:p['construction_notice']>str(SPLIT))),
   'finland':stat(sub(lambda p:p['country']=='FI')),
   'share_call_within_0_9mo_before_completion':{'k':sum(1 for p in pairs if -274<=p['rel_days']<=0),'n':len(pairs)},
   'share_call_before_completion':{'k':sum(1 for p in pairs if p['rel_days']<=0),'n':len(pairs)},
   'pairs':sorted(pairs,key=lambda p:p['rel_days'])}
# right-censoring check: how many construction projects with completion proxy already past, and followed
past=[x for x,Ed,w in cands if Ed<=END]; R['completed_by_dataset_end']={'n':len(past),'with_cpv39_followup':sum(1 for x in past if [m for m in matches(x) if '39' in m[1]])}
json.dump(R,open(os.path.join(HERE,'results','st02_calibration.json'),'w'),indent=1)
print(json.dumps({k:v for k,v in R.items() if k!='pairs'},indent=1))
for p in R['pairs']: print(p['country'],p['rel_days'],months(p['rel_days']),p['whole_building'],p['src'],p['title'],'|',p['ft'])
