exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'q15.py')).read().split("for k in ['new build','extension']:")[0])
def matches(x,maxlag=1100):
    tid,cc,d,b,ttl,k=x; st=stems(ttl); ds=distinct(st); out=[]
    for fd,ft,dv in later2[bkey(b)]:
        lag=(fd-d).days
        if 20<=lag<=maxlag:
            sh=st&stems(ft)
            if len(sh)>=3 or (len(sh)>=2 and sh&ds) or (len(sh&ds)>=1 and max(len(w) for w in sh&ds)>=6): out.append((lag,dv,ft))
    return out
base=[x for x in bld if x[2].year<=2024 and x[5]!='unclear']
furn=[x for x in base if not re.search(LOW,x[4])]
lowa=[x for x in base if re.search(LOW,x[4])]
hit=[(x,min(m)) for x in furn if (m:=matches(x))]
print('whole-building, known work type, started<=2024:',len(base),'| low-furniture assets',len(lowa),'hits',sum(1 for x in lowa if matches(x)))
print('furniture-relevant:',len(furn),'followed',len(hit),f'{len(hit)/len(furn):.0%}')
lags=[h[1][0] for h in hit]; q=statistics.quantiles(lags,n=4)
print('first fit-out lag days median',statistics.median(lags),'IQR',q[0],q[2],'months',round(statistics.median(lags)/30.4,1),round(q[0]/30.4,1),round(q[2]/30.4,1))
b=collections.Counter()
for l in lags: b[min(int(l/182.6),5)]+=1
print('half-year buckets',[b[i] for i in range(6)])
dv=collections.Counter()
for x,(l,d,ft) in hit: dv.update(d)
print('first follow-on divisions',dv.most_common())
for k in ['new build','extension','renovation']:
    s=[x for x in furn if x[5]==k]; h=[min(m)[0] for x in s if (m:=matches(x))]
    print(k,len(h),'/',len(s),'median',statistics.median(h) if h else None)
