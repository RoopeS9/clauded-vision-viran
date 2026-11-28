import duckdb, re, collections, statistics
c=duckdb.connect()
rows=c.sql("""select tender_id, any_value(country) cc, min(published_at)::date d,
 coalesce(any_value(buyer_id),'')||'|'||lower(coalesce(any_value(buyer_name),'')) b,
 string_agg(distinct lower(coalesce(title,'')),' ') ttl,
 string_agg(distinct lower(coalesce(title,'')||' '||coalesce(left(description,800),'')),' ') txt,
 flatten(list(cpv_codes)) cpvs
 from 'data/notices.parquet' where notice_type in ('prior_info','competition','award') and cpv_codes is not null and published_at is not null
 group by 1""").fetchall()
NEW=r"neubau|neue[nrs]? |new build|new (school|hospital|building)|nueva construcci|nuevo |nueva |construcción de (un|una)|nova construç|novo edif|nouveau|nouvelle construction|construction d.une? |uudisrakenn|uusi |uuden |nybygg|nytt |nye |ny skole|nieuwbouw|nuova |realizzazione|budowa|výstavba|novostavb|új "
EXT=r"erweiterung|anbau|extension|ampliaci|ampliaç|agrandissement|laajennu|lisärakenn|tillbyggnad|utbygging|påbygg|uitbreiding|ampliamento|rozbudow|přístavb|nástavb|bővítés"
REN=r"sanierung|renovier|umbau|modernisier|instandsetz|renovation|refurbish|retrofit|rehabilit|reabilita|requalifica|reforma|rénovation|réhabilitation|restructuration|réaménagement|peruskorja|korjaus|saneeraus|perusparann|ombyggnad|renovering|rehabilitering|oppussing|renovatie|verbouw|ristrutturazion|riqualificazion|adeguamento|remont|moderniz|przebudow|rekonstrukc|felújítás|korszerűsítés|uusiminen|utbyte"
WHOLE=('4521','45453','45454')
FIT={'39','30','32','38','33','44','37'}
def cls(txt,cpvs):
    e=bool(re.search(EXT,txt)); r=bool(re.search(REN,txt)) or any(x.startswith(('45453','45454')) for x in cpvs); n=bool(re.search(NEW,txt))
    if e: return 'extension'          # incl. extension+renovation
    if r: return 'renovation'
    if n: return 'new build'
    return 'unclear'
def stems(t): return {w[:6] for w in re.findall(r"[a-zäöåüéèøæßçãõáíóúñ]{5,}", t)}
bld=[]; later=collections.defaultdict(list)
for tid,cc,d,b,ttl,txt,cpvs in rows:
    cpvs=[x for x in (cpvs or []) if x]
    if any(x.startswith('45') for x in cpvs):
        if any(x.startswith(WHOLE) for x in cpvs): bld.append((tid,cc,d,b,ttl,cls(txt,cpvs)))
    elif {x[:2] for x in cpvs} & FIT:
        later[b].append((d,ttl,{x[:2] for x in cpvs}&FIT))
cnt=collections.Counter(x[5] for x in bld)
print('whole-building construction tenders (CPV 4521x/45453/45454):',len(bld))
for k,v in cnt.most_common(): print(f'  {k:12s} {v:4d} {v/len(bld):.0%}')
res=collections.defaultdict(lambda:{'n':0,'old':0,'hit_old':0,'lags':[],'divs':collections.Counter()})
for tid,cc,d,b,ttl,k in bld:
    R=res[k]; R['n']+=1
    hits=[(fd-d).days for fd,ft,dv in later[b] if 20<=(fd-d).days<=900 and len(stems(ttl)&stems(ft))>=3]
    divs=[dv for fd,ft,dv in later[b] if 20<=(fd-d).days<=900 and len(stems(ttl)&stems(ft))>=3]
    if hits: R['lags'].append(min(hits)); [R['divs'].update(x) for x in divs]
    if d.year<=2024:   # at least ~2 years observed
        R['old']+=1; R['hit_old']+= 1 if hits else 0
print('\nfit-out follow-up by project type (same buyer, project name repeated, 20-900 days)')
for k,R in res.items():
    lg=R['lags']; med=statistics.median(lg) if lg else None
    print(f"  {k:12s} n={R['n']:4d} followups={len(lg):3d} | started<=2024: {R['hit_old']}/{R['old']} | median lag {med} d | {dict(R['divs'].most_common(4))}")
