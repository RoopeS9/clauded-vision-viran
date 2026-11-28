"""Held-out test of ST01 (construction notice -> fit-out call). Run from the dataset folder.
  python3 analysis/heldout_st01.py --freeze   # training split only: derive window, write results/heldout_st01_frozen.json
  python3 analysis/heldout_st01.py            # run the test split against the frozen parameters (protocol: heldout_st01_protocol.md)
Matcher = st01_lib (matcher_v3: business-ID/full-name union-find buyer identity + matcher_v2 title rule), frozen."""
import sys, os, json, random, statistics, math, datetime as dt, collections, re
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from st01_lib import *
import duckdb
RES=os.path.join(HERE,'results'); FROZEN=os.path.join(RES,'heldout_st01_frozen.json')
END=duckdb.connect().sql("select max(published_at)::date from 'data/notices.parquet'").fetchall()[0][0]
CAP=1100; TRAIN_LAST=dt.date(2021,12,31); TEST_FIRST=dt.date(2022,1,1); TEST_LAST=END-dt.timedelta(days=CAP)
elig=sorted([x for x in bld if x[5]!='unclear' and not re.search(LOW,x[4])],key=lambda x:str(x[0]))
train=[x for x in elig if x[2]<=TRAIN_LAST]; test=[x for x in elig if TEST_FIRST<=x[2]<=TEST_LAST]
def lags(x): return sorted(m[0] for m in matches(x,CAP))
def lags39(x): return sorted(m[0] for m in matches(x,CAP) if '39' in m[1])
def pct(v,p):
    v=sorted(v); k=(len(v)-1)*p; f=int(k); c=min(f+1,len(v)-1); return v[f]+(v[c]-v[f])*(k-f)
def wilson(k,n,z=1.96):
    if n==0: return (None,None)
    p=k/n; d=1+z*z/n; c=p+z*z/(2*n); r=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)); return ((c-r)/d,(c+r)/d)
def mo(d): return None if d is None else round(d/30.4375,1)
if '--freeze' in sys.argv:
    L=[lags(x) for x in train]; first=[l[0] for l in L if l]
    P={'dataset_end':str(END),'train':{'first':'earliest','last':str(TRAIN_LAST),'n':len(train),'followed':len(first)},
       'p10':pct(first,.10),'p25':pct(first,.25),'median':pct(first,.5),'p75':pct(first,.75),'p90':pct(first,.90),'cap_days':CAP}
    for nm,(lo,hi) in {'w8090':(P['p10'],P['p90']),'wIQR':(P['p25'],P['p75'])}.items():
        k=sum(1 for l in L if l and lo<=l[0]<=hi); P[nm]={'lo':lo,'hi':hi,'train_in_window':k,'likelihood':k/len(train)}
    P['followed_rate']=len(first)/len(train)
    P['by_type']={}
    for t in ['new build','extension','renovation']:
        s=[x for x in train if x[5]==t]; Ls=[lags(x) for x in s]
        P['by_type'][t]={'n':len(s),'in_p10_p90':sum(1 for l in Ls if l and P['p10']<=l[0]<=P['p90']),'followed':sum(1 for l in Ls if l)}
    P['test_split']={'first':str(TEST_FIRST),'last':str(TEST_LAST)}
    json.dump(P,open(FROZEN,'w'),indent=1); print(json.dumps(P,indent=1)); sys.exit()
P=json.load(open(FROZEN)); rng=random.Random(20261128)
assert P['train']['n']==len(train), 'training set changed since freeze'
def evaluate(win,key):
    lo,hi=P[win]['lo'],P[win]['hi']; W=hi-lo; p=P[win]['likelihood']
    L=[lags(x) for x in test]; L39=[lags39(x) for x in test]
    hit=[1 if l and lo<=l[0]<=hi else 0 for l in L]
    hit_any=[1 if any(lo<=v<=hi for v in l) else 0 for l in L]
    hit39=[1 if l and lo<=l[0]<=hi else 0 for l in L39]
    followed=[1 if l else 0 for l in L]
    n=len(test)
    # baselines
    plc=[]  # placebo: same width, random offset inside [20, CAP-W], same matcher, first-lag rule
    for l in L:
        h=0; T=2000
        for _ in range(T):
            s=rng.uniform(20,CAP-W); h+= 1 if l and s<=l[0]<=s+W else 0
        plc.append(h/T)
    buyer_only=[1 if any(lo<=(fd-x[2]).days<=hi for fd,ft,dv in later2[bkey(x[3])]) else 0 for x in test]
    # negative control: shuffle buyers (the test building's title against a random other buyer's later notices)
    keys=list(later2.keys()); neg=[]
    for x in test:
        h=0; T=200
        for _ in range(T):
            k=rng.choice(keys); st=stems(x[4]); ds=distinct(st); ok=False
            for fd,ft,dv in later2[k]:
                lag=(fd-x[2]).days
                if lo<=lag<=hi:
                    sh=st&stems(ft)
                    if len(sh)>=3 or (len(sh)>=2 and sh&ds) or (len(sh&ds)>=1 and max(len(w) for w in sh&ds)>=6): ok=True;break
            h+=ok
        neg.append(h/T)
    def boot(v,f,B=10000):
        out=[]
        for _ in range(B):
            s=[v[rng.randrange(len(v))] for _ in v]; out.append(f(s))
        out.sort(); return [out[int(.025*B)],out[int(.975*B)]]
    mean=lambda s: sum(s)/len(s) if s else float('nan')
    lead=[l[0] for l,h in zip(L,hit) if h]; lead_all=[l[0] for l in L if l]
    R={'window_days':[lo,hi],'window_months':[mo(lo),mo(hi)],'n_test':n,
       'stated_likelihood':p,
       'hit_in_window_first':{'k':sum(hit),'rate':mean(hit),'wilson':wilson(sum(hit),n),'boot':boot(hit,mean)},
       'hit_in_window_any':{'k':sum(hit_any),'rate':mean(hit_any),'wilson':wilson(sum(hit_any),n)},
       'hit_in_window_first_cpv39only':{'k':sum(hit39),'rate':mean(hit39),'wilson':wilson(sum(hit39),n)},
       'followed_within_cap':{'k':sum(followed),'rate':mean(followed),'wilson':wilson(sum(followed),n)},
       'conditional_in_window_given_followed':{'k':sum(hit),'n':sum(followed),'rate':sum(hit)/sum(followed) if sum(followed) else None},
       'lead_time_days_in_window':{'n':len(lead),'median':statistics.median(lead) if lead else None,'median_months':mo(statistics.median(lead)) if lead else None,
            'boot_median':boot(lead,statistics.median) if len(lead)>1 else None},
       'lead_time_days_all_followed':{'n':len(lead_all),'median':statistics.median(lead_all) if lead_all else None,'median_months':mo(statistics.median(lead_all)) if lead_all else None,
            'boot_median':boot(lead_all,statistics.median) if len(lead_all)>1 else None,'train_median_days':P['median']},
       'baseline_placebo_random_offset':{'expected_rate':mean(plc)},
       'baseline_buyer_only_any_fitout_in_window':{'k':sum(buyer_only),'rate':mean(buyer_only)},
       'baseline_naive_no_window_followed_within_36mo':{'rate':mean(followed)},
       'negative_control_shuffled_buyer':{'expected_rate':mean(neg)},
       'calibration':{'stated':p,'observed':mean(hit),'abs_gap':abs(p-mean(hit)),'brier_stated':mean([(p-h)**2 for h in hit]),
                      'brier_always_0.5':mean([(0.5-h)**2 for h in hit]),'brier_base_rate_of_naive_followed':mean([(P['followed_rate']-h)**2 for h in hit])},
       'by_type':{}}
    R['placebo_boot']=boot(plc,mean,2000)
    # permutation-ish: P(placebo >= observed) approximated by simulation of per-building probabilities
    sims=[sum(1 for q in plc if rng.random()<q) for _ in range(20000)]
    R['p_value_vs_placebo']=sum(1 for s in sims if s>=sum(hit))/len(sims)
    for t in ['new build','extension','renovation']:
        idx=[i for i,x in enumerate(test) if x[5]==t]; k=sum(hit[i] for i in idx)
        R['by_type'][t]={'n':len(idx),'hit':k,'wilson':wilson(k,len(idx))}
    R['by_country']=dict(collections.Counter(x[1] for x in test))
    R['rows']=[{'country':x[1],'start':str(x[2]),'type':x[5],'buyer':x[3].split('|',1)[1][:50],'title':x[4][:80],'lags_days':l[:3],'hit':h} for x,l,h in zip(test,L,hit)]
    return R
out={'protocol':'heldout_st01_protocol.md','dataset_end':str(END),'frozen':P,'n_train':len(train),'n_test':len(test),
     'primary_p10_p90':evaluate('w8090','a'),'secondary_iqr':evaluate('wIQR','b')}
# exploratory censored forward read on 2025+ starts (NOT scored; windows not closed)
F=lambda e:sum(1 for x in train if (l:=lags(x)) and l[0]<=e)/len(train)
fw=[x for x in elig if x[2]>TEST_LAST]; obs=exp=0; rows=collections.Counter()
for x in fw:
    e=min((END-x[2]).days,CAP); l=lags(x); obs+=1 if l else 0; exp+=F(e)
    rows[x[2].year]+=1
out['exploratory_forward_2025plus']={'n':len(fw),'observed_followed_so_far':obs,'expected_under_train_distribution':round(exp,1),'by_year':dict(rows),
   'note':'Windows not closed; right-censored. Dataset coverage is denser after Dec 2025 (TED), so observed may exceed expected for coverage reasons.'}
json.dump(out,open(os.path.join(RES,'heldout_st01.json'),'w'),indent=1,default=str); print(json.dumps({k:v for k,v in out.items() if k!='primary_p10_p90' and k!='secondary_iqr'},indent=1,default=str))
for k in ('primary_p10_p90','secondary_iqr'):
    r=dict(out[k]); r.pop('rows'); print(k,json.dumps(r,indent=1,default=str))
