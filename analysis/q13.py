exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'q12.py')).read().split("tot=collections.Counter()")[0])
for tid,cc,d,b,ttl,k in bld:
    if d.year>2024 or k!='new build': continue
    st=stems(ttl)
    same=[(fd,ft) for fd,ft,dv in later[b] if (fd-d).days>=20 and len(st&stems(ft))>=3]
    if same: continue
    print(f"\n[{cc} {d}] {b.split('|')[1][:40]} :: {ttl[:90]}")
    for fd,ft,dv in sorted(later[b])[:3]:
        if (fd-d).days>=20: print(f"   same buyer {fd} {ft[:80]}")
    oth=[(bb,fd,ft) for bb,fd,ft in allfit if bb!=b and len(st&stems(ft))>=3 and (fd-d).days>=20][:2]
    for bb,fd,ft in oth: print(f"   OTHER buyer {bb.split('|')[1][:30]} {fd} {ft[:70]}")
