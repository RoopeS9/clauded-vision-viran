exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'q11.py')).read().split("cnt=collections.Counter")[0])
import unicodedata
def norm(s): return re.sub(r'[^a-z ]','',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).split()
# buyer key by normalized name only (first 3 words) -> merges id/spelling variants
def bkey(b): return ' '.join(norm(b.split('|',1)[1])[:3])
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
