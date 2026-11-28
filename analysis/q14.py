exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'q11.py')).read().split("cnt=collections.Counter")[0])
import unicodedata
def norm(s): return re.sub(r'[^a-z ]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).split()
# Buyer identity (v3): two buyers are the same if they share a normalised business ID
# (country prefix, spaces, dashes stripped) or the same full normalised name. Union-find over both.
# Replaces the v2 rule (first 3 name words), which merged three Spanish universities.
PLACEHOLDER_ID=re.compile(r'^(ORG\d+|COM|PUBL|EP|NA|NONE|NULL|TBD|0+)$')
def norm_id(i,cc=None):
    if not i: return None
    s=re.sub(r'[\s\-./]','',i.upper())
    s=re.sub(r'^[A-Z]{2}(?=\d)','',s)       # strip a country prefix (FI0201256 -> 0201256)
    if len(s)<5 or PLACEHOLDER_ID.match(s) or not re.search(r'\d',s): return None
    return (cc or '')+':'+s
def norm_name(n): return ' '.join(norm(n or ''))
_uf={}
def _find(x):
    _uf.setdefault(x,x)
    while _uf[x]!=x: _uf[x]=_uf[_uf[x]]; x=_uf[x]
    return x
def _union(a,b): _uf[_find(a)]=_find(b)
for _bid,_bn,_cc in c.sql("select buyer_id,buyer_name,country from 'data/notices.parquet' where buyer_name is not null or buyer_id is not null").fetchall():
    _n=norm_name(_bn); _i=norm_id(_bid,_cc)
    if _n: _find('n:'+_n)
    if _i: _find('i:'+_i)
    if _n and _i: _union('n:'+_n,'i:'+_i)
def bkey(b,cc=None):
    i,n=b.split('|',1); k=norm_id(i,cc) if i else None
    nn=norm_name(n)
    if nn: return _find('n:'+nn)
    return _find('i:'+k) if k else ''
df=collections.Counter()
alltitles=[ttl for *_,ttl,txt,cp in rows]
for t in alltitles: df.update(set(stems(t)))
N=len(alltitles)
def distinct(s): return {w for w in s if df[w]/N<0.003}
later2=collections.defaultdict(list)
for b,L in later.items(): later2[bkey(b)].extend(L)
def match(ttl,d,b,maxlag):
    st=stems(ttl); ds=distinct(st)
    out=[]
    for fd,ft,dv in later2[bkey(b)]:
        lag=(fd-d).days
        if 20<=lag<=maxlag:
            sh=st&stems(ft)
            if len(sh)>=3 or (len(sh)>=2 and sh&ds) or (len(sh&ds)>=1 and len(ds)>=1 and max(len(w) for w in sh&ds)>=6): out.append(lag)
    return out
for maxlag in (900,1100):
    print('max lag',maxlag)
    for k in ['new build','extension','renovation','unclear']:
        sub=[x for x in bld if x[5]==k and x[2].year<=2024]
        hits=[min(m) for x in sub if (m:=match(x[4],x[2],x[3],maxlag))]
        print(f'   {k:11s} {len(hits)}/{len(sub)} = {len(hits)/len(sub):.0%}  median lag {statistics.median(hits) if hits else "-"} d')
print('=== spot check new builds, maxlag 1100')
for tid,cc,d,b,ttl,k in bld:
    if k!='new build' or d.year>2024: continue
    st=stems(ttl); ds=distinct(st)
    for fd,ft,dv in later2[bkey(b)]:
        lag=(fd-d).days
        if 20<=lag<=1100:
            sh=st&stems(ft)
            if len(sh)>=3 or (len(sh)>=2 and sh&ds) or (len(sh&ds)>=1 and max(len(w) for w in sh&ds)>=6):
                print(f"{lag:4d}d | {ttl[:55]} || {ft[:60]} || {sorted(sh)[:3]}"); break
