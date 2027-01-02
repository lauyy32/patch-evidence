"""Strict stopping, continuous envelope, equal weight per repository."""
from base import *
from fractions import Fraction
def critical(full,prefixes):
    peak=0;harm=0
    for c,y in prefixes:
        if not 0<=c<=1 or y not in (0,1):raise ValueError('bad trace')
        if c>peak:
            peak=c
            if full and not y:harm=c
    return harm
def threshold(records,alpha):
    groups=defaultdict(Counter)
    for repo,full,prefixes in records:groups[repo][critical(full,prefixes)]+=1
    events=defaultdict(Fraction);events[0]=Fraction(0)
    for row in groups.values():
        count_total=sum(row.values())
        for c,count in row.items():events[c]+=Fraction(count,count_total)
    g=len(groups);remaining=Fraction(g)
    for c,w in sorted(events.items()):
        remaining-=w
        if remaining+1<=Fraction(str(alpha))*(g+1):return c
    return math.inf
def winner(xs,check,method):
    ids=[j for j,x in enumerate(xs) if x is not None]
    if not ids:return -1,0.
    sc=scores([xs[j] for j in ids])
    ranked=[j for v,j in sorted(zip(sc,ids),key=lambda z:(-round(z[0][method],12),z[1]))]
    best=-1;grade=-2;bad=0
    for j in ranked:
        y=check(j)
        if y not in (-1,0,1):raise ValueError('unknown grade')
        if y>grade:best=j;grade=y
        if y==1:break
        bad+=int(y==-1)
    x=xs[best]
    if grade!=1 or not x:return best,0.
    others=[xs[j] for j in ranked if j!=best]
    unconfirmed=math.prod(1-2*len(x&z)/(len(x)+len(z)) for z in others)
    cov=len(x&set().union(*others))/len(x)
    return best,(.55*(1-unconfirmed)+.45*cov)/(1+.5*bad)
def adaptive(generate,check,cut,method='ptv',schedule=(2,4,8)):
    """Generate only a new suffix. check(i) returns -1, 0 or 1. None denotes invalid."""
    if not cut>=0:raise ValueError('nonnegative threshold required')
    xs=[];cache={}
    def grade(i):
        if i not in cache:cache[i]=check(i)
        return cache[i]
    if not schedule or any(a>=b for a,b in zip((0,)+tuple(schedule),schedule)):raise ValueError
    for n in schedule:
        for i in range(len(xs),n):xs.append(generate(i))
        j,c=winner(xs,grade,method)
        if j>=0 and c>cut:break
    return j,n,len(cache)
def run():
    sys.path.insert(0,str(ROOT/'corroboration'))
    import pools,activity
    tok=activity.load();out=[]
    traces=defaultdict(list)
    for dev in (True,False):
        for stage,r,t,p in pools.pools(dev):
            if stage=='26':continue
            z=[(row,cost[18]) for row,cost in zip(p,tok[t]) if row[0]][:8]
            xs=[v[2] if v[1] else None for v,c in z]
            for method in ['ptv','ao','sct']:
                trace=[]
                for k in sorted({min(i,len(z)) for i in (2,4,8)}):
                    j,c=winner(xs[:k],lambda i:z[i][0][3],method)
                    trace.append((c,int(z[j][0][4]) if j>=0 else 0,sum(v for a,v in z[:k]),k))
                traces[method,dev].append((r.lower(),t,trace))
    for method in ('ptv','ao','sct'):
        dev=traces[method,True];test=traces[method,False]
        seen={r for r,t,z in dev};external={r for r,t,z in test}
        print(method,len(dev),len(seen),len(test),len(external),'overlap',len(seen&external))
        for sample in ['replication','disjoint']:
            records=[(r,z[-1][1],[(c,y) for c,y,w,k in z[:-1]]) for r,t,z in dev if sample=='replication' or r not in external]
            for alpha in [0,.01,.02,.03,.04,.05]:
                cut=threshold(records,alpha)
                full=passed=saved=total=harm=gain=0;repos=defaultdict(list)
                for r,t,z in test:
                    c,y,tok0,k=next((a for a in z[:-1] if a[0]>cut),z[-1])
                    _,yf,tf,_=z[-1];full+=yf;passed+=y
                    saved+=tf-tok0;total+=tf;harm+=int(yf>y);gain+=int(y>yf)
                    repos[r].append(int(yf>y))
                out.append(dict(kernel=method,split=sample,cal_repos=len({r for r,_,_ in records}),
                    alpha=alpha,cut=round(cut,12),n=len(test),full=full,passed=passed,harm=harm,gain=gain,
                    repo_regret=round(100*mean(mean(v) for v in repos.values()),4),
                    saved_tokens=saved,full_tokens=total,saved_pct=round(100*saved/total,4)))
    write('calibration.csv',out)
if __name__=='__main__':run()
