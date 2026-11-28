"""Old (first-3-words) vs new (ID / full-name union-find) buyer matching for the q16 numbers, plus a 20-match spot-check sample. Run from dataset folder."""
import sys,os,random,statistics,collections,json
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import st01_lib as S
from st01_lib import *
G=S._g
def run(label):
    base=[x for x in G['bld'] if x[2].year<=2024 and x[5]!='unclear']
    furn=sorted([x for x in base if not re.search(LOW,x[4])],key=lambda x:str(x[0]))
    hit=[(x,min(m)) for x in furn if (m:=G['matches'](x))]
    lg=[h[1][0] for h in hit]; q=statistics.quantiles(lg,n=4)
    mo=lambda d: round(d/30.4375,1)
    R={'n_furniture_relevant':len(furn),'n_followed':len(hit),'rate':round(len(hit)/len(furn),3),'median_months':mo(statistics.median(lg)),'iqr_months':[mo(q[0]),mo(q[2])],
       'median_days':statistics.median(lg),'by_type':{}}
    for t in ['new build','extension','renovation']:
        s=[x for x in furn if x[5]==t]; h=[min(m)[0] for x in s if (m:=G['matches'](x))]
        R['by_type'][t]={'n':len(s),'followed':len(h),'rate':round(len(h)/len(s),3),'median_months':mo(statistics.median(h)) if h else None}
    dv=collections.Counter()
    for x,(l,d,ft) in hit: dv.update(d)
    R['first_followon_divisions']=dict(dv.most_common())
    return R,hit
new,hit_new=run('new')
# old rule
import unicodedata
def old_key(b): return ' '.join(G['norm'](b.split('|',1)[1])[:3])
new_later2=G['later2']; old=collections.defaultdict(list)
for b,Ls in G['later'].items(): old[old_key(b)].extend(Ls)
# old bkey also used in matches(): swap both
new_bkey=G['bkey']; G['bkey']=old_key; G['later2']=old
oldR,_=run('old')
G['bkey']=new_bkey; G['later2']=new_later2
res={'old_3word_name':oldR,'new_id_or_fullname':new}
# which buildings gained / lost a follow-up
json.dump(res,open(os.path.join(HERE,'results','st01_recomputed.json'),'w'),indent=1); print(json.dumps(res,indent=1))
random.seed(20261128); smp=random.sample(hit_new,20)
with open(os.path.join(HERE,'results','st01_spotcheck_sample.txt'),'w') as f:
    for i,(x,l) in enumerate(smp,1):
        m=min(G['matches'](x)); f.write(f"{i} {x[1]} {x[2]} | {x[3].split('|',1)[1][:60]} | {x[4][:160]} => {m[0]} d | {m[2][:160]} | {sorted(m[1])}\n")
