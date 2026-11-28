exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'q14.py')).read().split("for maxlag in")[0])
import datetime as dt
LOW=r"piscin|swimming|uimahal|svømme|schwimm|piscina|palestra|sports|sport|idrett|liikunta|areena|stadion|gymnase|polideport|parking|garage|depot|varikko|bridge|silta"
for k in ['new build','extension']:
    sub=[x for x in bld if x[5]==k and x[2].year<=2024]
    def rate(xs): 
        h=sum(1 for x in xs if match(x[4],x[2],x[3],1100)); return f"{h}/{len(xs)}"
    old=[x for x in sub if x[2]<=dt.date(2023,6,30)]; young=[x for x in sub if x[2]>dt.date(2023,6,30)]
    low=[x for x in sub if re.search(LOW,x[4])]; rest=[x for x in sub if not re.search(LOW,x[4])]
    yrs=collections.Counter(x[2].year for x in sub)
    print(k, '| all',rate(sub),'| start<=mid-2023',rate(old),'| start after mid-2023',rate(young),'| low-furniture assets',rate(low),'| other',rate(rest),'| years',sorted(yrs.items()))
