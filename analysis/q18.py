import duckdb, re, collections, unicodedata
c=duckdb.connect()
rows=c.sql("""select tender_id, country, min(published_at)::date d, any_value(buyer_name) b, any_value(buyer_id) bid,
  any_value(title) t, flatten(list(cpv_codes)) cpvs, any_value(url) url, max(value) v
  from 'data/notices.parquet' where notice_type in ('competition','prior_info','award') and cpv_codes is not null group by 1,2""").fetchall()
def norm(s): return unicodedata.normalize('NFKD',s or '').encode('ascii','ignore').decode().lower()
def stems(t): return {w[:6] for w in re.findall(r"[a-z]{6,}", norm(t))}
df=collections.Counter()
for r in rows: df.update(stems(r[5]))
N=len(rows)
GEN=set('hankin kalust laitte laborat tarvik puitej toimit kemika yliopi kaupun hyvinv sairaa koulun koulu  rakenn uusien uuden suomi_ ostopa palvel ammatt opetus valine'.split())
by=collections.defaultdict(list)
for r in rows:
    if r[1]!='FI': continue
    divs={x[:2] for x in (r[6] or []) if x}
    kind='F' if ('39' in divs and any(x.startswith('391') for x in r[6] if x)) else ('L' if '38' in divs else ('C' if any(x.startswith(('4521','45453','45454')) for x in r[6] if x) else None))
    if kind: by[(r[4] or norm(r[3]))].append((kind,r))
out=[]
for b,L in by.items():
    F=[r for k,r in L if k=='F']; Lb=[r for k,r in L if k=='L']; C=[r for k,r in L if k=='C']
    for f in F:
        fs={w for w in stems(f[5]) if df[w]/N<0.002 and w not in GEN}
        for l in Lb:
            sh=fs & stems(l[5])
            if sh and abs((l[2]-f[2]).days)<=730:
                cs=[x for x in C if stems(x[5])&sh]
                out.append((len(cs)>0,f,l,sh,cs))
seen=set()
for hasC,f,l,sh,cs in sorted(out,key=lambda o:(not o[0],o[1][2])):
    k=(f[0],l[0])
    if k in seen: continue
    seen.add(k)
    print(f"\n{'[+construction] ' if hasC else ''}{f[3][:40]} | shared {sorted(sh)}")
    for x in cs[:2]: print('   C',x[2],x[5][:90],x[8])
    print('   F',f[2],f[5][:90],f[8]); print('   L',l[2],l[5][:90],l[8])
