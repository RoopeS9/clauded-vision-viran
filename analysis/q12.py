import duckdb, re, collections, statistics
exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'q11.py')).read().split("cnt=collections.Counter")[0])
src=dict(c.sql("select tender_id, string_agg(distinct source, ',') from 'data/notices.parquet' group by 1").fetchall())
# all FIT notices, any buyer
allfit=[(b,d,ttl) for b,L in later.items() for (d,ttl,dv) in L]
FURN=r"kaluste|möbl|möbel|mobiliá|mobilier|mobiliario|arredi|furniture|inventar|møbler|meubilair|meble|nábytek|interior|einrichtung|kalustu|équipement mobilier"
tot=collections.Counter()
for tid,cc,d,b,ttl,k in bld:
    if d.year>2024: continue
    st=stems(ttl); tot[(k,'n')]+=1
    same=[(fd-d).days for fd,ft,dv in later[b] if (fd-d).days>=20 and len(st&stems(ft))>=3]
    if same:
        tot[(k,'A name match <=900d')]+= any(x<=900 for x in same)
        tot[(k,'B name match any lag')]+=1
    if any((fd-d).days>=20 for fd,ft,dv in later[b]): tot[(k,'C buyer has ANY later fit-out CPV notice')]+=1
    if any(bb!=b and len(st&stems(ft))>=3 and (fd-d).days>=20 for bb,fd,ft in allfit): tot[(k,'D name match, DIFFERENT buyer')]+=1
    if re.search(FURN, ttl): tot[(k,'E furniture named in construction title')]+=1
    s=src.get(tid,''); tot[(k,'F TED-only source')]+= s=='ted'
for k in ['new build','extension','renovation']:
    n=tot[(k,'n')]; print(k,'n',n)
    for lab in ['A name match <=900d','B name match any lag','C buyer has ANY later fit-out CPV notice','D name match, DIFFERENT buyer','E furniture named in construction title','F TED-only source']:
        print(f'   {lab:45s} {tot[(k,lab)]}')
# years of the old new-builds and data coverage for follow-up years
print(c.sql("select year(published_at) y, count(*) from 'data/notices.parquet' where notice_type is not null and published_at between '2017-01-01' and '2025-11-30' group by 1 order by 1").fetchall())
