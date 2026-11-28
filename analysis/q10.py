import duckdb, re, collections, statistics
c=duckdb.connect()
rows=c.sql("""select tender_id, any_value(country) cc, min(published_at)::date d,
 string_agg(distinct lower(coalesce(title,'')||' '||coalesce(left(description,600),'')),' ') txt,
 flatten(list(cpv_codes)) cpvs
 from 'data/notices.parquet' where notice_type in ('prior_info','competition','award') and cpv_codes is not null
 group by 1""").fetchall()
NEW=r"neubau|new build|nueva construcci|construcción de (un|una|nuevo|nueva)|nova construç|construção d|construction d'un|construction d.une|nouveau|nouvelle|uudisrakenn|uusi koulu|uuden koulun|nybygg|nybyggnad|nybyggnation|nieuwbouw|nuova costruzione|nuova scuola|realizzazione (di )?(una |un )?nuov|budowa|výstavba|novostavb|új épület"
EXT=r"erweiterung|anbau|extension|ampliaci|ampliaç|agrandissement|laajennu|lisärakenn|tillbyggnad|utbygging|påbygg|uitbreiding|ampliamento|rozbudow|přístavb|nástavb|bővítés"
REN=r"sanierung|renovier|umbau|modernisier|instandsetz|renovation|refurbish|retrofit|rehabilit|reabilita|requalifica|reforma|rénovation|réhabilitation|restructuration|réaménagement|peruskorja|korjaus|saneeraus|perusparann|ombyggnad|renovering|rehabilitering|oppussing|renovatie|verbouw|ristrutturazion|riqualificazion|adeguamento|remont|moderniz|przebudow|rekonstrukc|felújítás|korszerűsítés"
BLD=('45210','45211','45212','45213','45214','45215','45216','45453','45454','45262','45300','45310','45320','45330','45400','45410','45420','45430','45440','45450')
def cls(txt,cpvs):
    n=bool(re.search(NEW,txt)); e=bool(re.search(EXT,txt)); r=bool(re.search(REN,txt))
    if any(x.startswith(('45453','45454')) for x in cpvs): r=True
    if e and r: return 'extension+renovation'
    if e: return 'extension'
    if r and n: return 'renovation'   # 'nouveau' etc. often appear in renovation text
    if r: return 'renovation'
    if n: return 'new build'
    return 'unclear'
proj={}
for tid,cc,d,txt,cpvs in rows:
    cpvs=[x for x in (cpvs or []) if x]
    if not any(x.startswith(BLD) for x in cpvs): continue
    proj[str(tid)]=(cc,d,cls(txt,cpvs))
cnt=collections.Counter(v[2] for v in proj.values())
print('building-construction tenders:',len(proj)); 
for k,v in cnt.most_common(): print(f'  {k:22s} {v:5d}  {v/len(proj):.0%}')
print('by country (top):')
bc=collections.defaultdict(collections.Counter)
for cc,d,k in proj.values(): bc[cc][k]+=1
for cc in sorted(bc,key=lambda x:-sum(bc[x].values()))[:8]:
    t=sum(bc[cc].values()); print(' ',cc,t,{k:f"{v/t:.0%}" for k,v in bc[cc].most_common(4)})
import pickle; pickle.dump(proj,open('proj_cls.pkl','wb'))
