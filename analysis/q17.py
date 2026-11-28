exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'q15.py')).read().split("for k in ['new build','extension']:")[0])
# all construction-type whole-building projects (any year) -> follow-ups split by division; keep those with both 39 and 38
res=[]
for x in bld:
    tid,cc,d,b,ttl,k=x; st=stems(ttl); ds=distinct(st); hits=[]
    for fd,ft,dv in later2[bkey(b)]:
        lag=(fd-d).days
        if 20<=lag<=1100:
            sh=st&stems(ft)
            if len(sh)>=3 or (len(sh)>=2 and sh&ds) or (len(sh&ds)>=1 and max(len(w) for w in sh&ds)>=6): hits.append((fd,ft,dv))
    divs=set().union(*[h[2] for h in hits]) if hits else set()
    if '38' in divs and ('39' in divs):
        res.append((x,hits))
print('projects with both furniture(39) and lab(38) follow-ups:',len(res))
for (tid,cc,d,b,ttl,k),hits in sorted(res,key=lambda r:(r[0][1]!='FI',r[0][2])):
    print(f"\n[{cc}] {d} {b.split('|')[1][:45]} :: {ttl[:110]}")
    for fd,ft,dv in sorted(hits): print('   ',fd,sorted(dv),ft[:100])
