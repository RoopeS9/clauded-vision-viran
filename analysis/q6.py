import duckdb, re, collections
c=duckdb.connect()
c.sql("create view n as select * from 'data/notices.parquet' where notice_type is not null")
rows=c.sql("""select tender_id, notice_type, published_at::date d, country, coalesce(buyer_id,'')||'|'||lower(coalesce(buyer_name,'')) b, buyer_name, title, cpv_codes, value
from n where cpv_codes is not null""").fetchall()
FIT={'39':'furniture','32':'AV/telecom','38':'lab','33':'medical','30':'IT hw','31':'electrical','44':'fittings','35':'security','37':'sports/music','22':'library/print','48':'software','42':'machinery','50':'maintenance','90':'cleaning','79':'services','55':'catering'}
stop=set('the and for of to in a de la le des du och och av för til og på i und der die das van het en voor met ja sekä hankinta hankinnat tender services palvelut supply contract project projekt suomi sverige norge deutschland nederland france – - / framework agreement puitesopimus'.split())
def toks(t):
    return {w for w in re.findall(r"[a-zäöåüéèøæß0-9]{4,}", (t or '').lower()) if w not in stop and not w.isdigit()}
byb=collections.defaultdict(list)
for r in rows: byb[r[4]].append(r)
out=[]
for b,lst in byb.items():
    cons={}
    for r in lst:
        if any(x.startswith('45') for x in r[7]) and r[2]:
            t=r[0]; cons.setdefault(t,r)
            if r[2]<cons[t][2]: cons[t]=r
    if not cons: continue
    later={}
    for r in lst:
        if r[2] is None or any(x.startswith('45') for x in r[7]): continue
        divs={x[:2] for x in r[7]} & set(FIT)
        if not divs: continue
        later.setdefault(r[0],r)
        if r[2]<later[r[0]][2]: later[r[0]]=r
    for ct,cr in cons.items():
        ctk=toks(cr[6])
        for lt,lr in later.items():
            gap=(lr[2]-cr[2]).days
            if 20<=gap<=900:
                ov=ctk & toks(lr[6])
                if ov: out.append((len(ov),gap,cr,lr,ov))
out.sort(key=lambda x:(-x[0],-x[1]))
seen=set()
for ov,gap,cr,lr,w in out[:300]:
    k=(cr[0],lr[0])
    if k in seen: continue
    seen.add(k)
    print(f"{ov} | {gap}d | {cr[3]} | {cr[5][:40]}\n   BUILD {cr[2]} {cr[1]} {cr[6][:90]} [{','.join(cr[7][:2])}] {cr[8]}\n   NEXT  {lr[2]} {lr[1]} {lr[6][:90]} [{','.join(lr[7][:2])}] {lr[8]}\n   shared: {sorted(w)[:6]}")
print('total pairs',len(out))
print('=====')
import statistics
strong=[x for x in out if x[0]>=5]
# per follow-up tender: earliest build signal
best={}
for ov,gap,cr,lr,w in strong:
    k=lr[0]
    if k not in best or gap>best[k][1]: best[k]=(ov,gap,cr,lr)
gaps=[v[1] for v in best.values()]
print('followups',len(best),'buyers',len({v[2][4] for v in best.values()}),'median gap',statistics.median(gaps), 'quartiles',statistics.quantiles(gaps,n=4))
bk=collections.Counter()
for g in gaps: bk['<6m' if g<183 else '6-12m' if g<365 else '12-18m' if g<548 else '18-24m' if g<730 else '24m+']+=1
print(bk)
dv=collections.Counter()
for v in best.values():
    for d in {x[:2] for x in v[3][7]} & set(FIT): dv[FIT[d]]+=1
print(dv.most_common())
print(collections.Counter(v[2][3] for v in best.values()).most_common(8))
print('=== split')
import datetime as dt
for cut in [dt.date(2025,1,1), dt.date(2025,7,1), dt.date(2026,1,1)]:
    tr=sum(1 for v in best.values() if v[3][2]<cut); te=len(best)-tr
    pend=sum(1 for v in best.values() if v[2][2]<cut<=v[3][2])
    print(cut,'train',tr,'test',te,'test with signal before cut',pend)
print('=== latest-anchor')
# for each follow-up in strong set, earliest and latest matching construction notice before it
fl=collections.defaultdict(list)
for ov,gap,cr,lr,w in strong: fl[lr[0]].append(gap)
first=[max(v) for v in fl.values()]; last=[min(v) for v in fl.values()]
for name,arr in [('first construction notice',first),('latest construction notice',last)]:
    q=statistics.quantiles(arr,n=4); print(name,'median',statistics.median(arr),'IQR',q[0],q[2],'n',len(arr))
