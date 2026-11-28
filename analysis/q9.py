import duckdb, re, collections, statistics, datetime as dt
c=duckdb.connect()
c.sql("create view n as select * from 'data/notices.parquet' where notice_type is not null and published_at is not null")
rows=c.sql("""select tender_id, notice_type, published_at::date d, country, coalesce(buyer_id,'')||'|'||lower(coalesce(buyer_name,'')) b, buyer_name, title, cpv_codes, value, source
from n where cpv_codes is not null and len(cpv_codes)>0""").fetchall()
FIT={'39','30','32','38','33','44','37','31','35'}
BUILD=('45210','45211','45212','45213','45214','45215','45216','45453','45454','45262','45300','45310','45320','45330','45400','45410','45420','45430','45440','45450')
stop=set('suomi rakennustyöt hankinta hankinnat urakka urakan urakat kaupunki kunta kunnan kaupungin palvelut puitejärjestely sekä tekninen'.split())
def stems(t):  # 6-char prefixes handle Finnish/Portuguese inflection
    return {w[:6] for w in re.findall(r"[a-zäöåüéèøæßçãõáíóú]{5,}", (t or '').lower()) if w not in stop}
byb=collections.defaultdict(list)
for r in rows: byb[r[4]].append(r)
fi_pairs=[]; projects=[]
for b,lst in byb.items():
    cons={}
    for r in lst:
        if any(x.startswith(BUILD) for x in r[7]):
            if r[0] not in cons or r[2]<cons[r[0]][2]: cons[r[0]]=r
    later={}
    for r in lst:
        if any(x.startswith('45') for x in r[7]): continue
        if not ({x[:2] for x in r[7]} & FIT): continue
        if r[0] not in later or r[2]<later[r[0]][2]: later[r[0]]=r
    for ct,cr in cons.items():
        hits=[]
        for lt,lr in later.items():
            gap=(lr[2]-cr[2]).days
            ov=stems(cr[6]) & stems(lr[6])
            if 20<=gap<=900 and len(ov)>=3: hits.append((gap,lr,ov))
        projects.append((cr,hits))
        if cr[3]=='FI' and hits:
            for h in hits: fi_pairs.append((cr,h))
print('=== FI pairs (>=3 shared stems)')
seen=set()
for cr,(gap,lr,ov) in sorted(fi_pairs,key=lambda x:-len(x[1][2])):
    if (cr[0],lr[0]) in seen: continue
    seen.add((cr[0],lr[0]))
    print(f"{gap}d | {cr[5][:35]} | BUILD {cr[2]} {cr[1]} {cr[6][:70]} | NEXT {lr[2]} {lr[1]} {lr[6][:70]} [{lr[7][0]}] | {sorted(ov)[:5]}")
print('=== denominators: building-construction projects by first-notice year, share with any fit-out follow-up')
by=collections.defaultdict(lambda:[0,0])
for cr,h in projects:
    y=cr[2].year; by[y][0]+=1; by[y][1]+= 1 if h else 0
for y in sorted(by): 
    if y>=2016: print(y, by[y])
print('=== FI live candidates: building construction award/call in 2025-2026, no fit-out yet')
for cr,h in projects:
    if cr[3]=='FI' and cr[2]>=dt.date(2025,6,1) and not h and (cr[8] or 0)>=2e6:
        print(cr[2], cr[1], cr[5][:35], '|', cr[6][:90], '|', cr[8])
