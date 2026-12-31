"""Recheck R23 exact bounds, account for cached probes, and test an adaptive prefix."""
import sys
from evaluate import D,collect,stats,write,Counter
from select25 import scores,choose
sys.path.insert(0,str(D.parent/'asymmetric'))
from power import select
from pick import ranks

def certificate(z,m,n,mode):
    valid=[i for i in range(m) if z[i][1]]
    pool=[set(z[i][2]) for i in valid]
    votes=[set(v[2]) if v[1] else None for v in z[m:m+n]]
    if not pool:return -1,-1,0,0
    win,h=select(pool,[lambda x=x:x for x in votes],mode)
    c=Counter(e for s in votes[:h] if s for e in s)
    tie=ranks(pool)
    order=[valid[i] for i in sorted(range(len(pool)),key=lambda i:(sum(c[e]**2 for e in pool[i]),tie[i]),reverse=True)]
    assert valid[win]==order[0]
    observed={}
    for i in order[:n-h]:
        observed[i]=z[i][4]
        if observed[i]==1:break
    return order[0],max(order,key=lambda i:observed.get(i,0)),h,len(observed)

def fixed(tasks,calc):
    rows=[]
    for m,n in [(4,4),(8,8),(4,12)]:
        y0=[];yp=[];ye=[]
        count=Counter()
        for r,t,z,y in tasks:
            z=z[:4]+z[8:12] if m==4 and n==4 else z
            y=y[:4]+y[8:12] if m==4 and n==4 else y
            w,p,h,c=certificate(z,m,n,'pairwise')
            v,e,l,d=certificate(z,m,n,'exact')
            pool=[set(x[2]) for x in z[:m] if x[1]]
            cts=Counter(a for x in z[m:] if x[1] for a in x[2])
            tie=ranks(pool)
            order=[i for i in range(m) if z[i][1]]
            full=max(range(len(pool)),key=lambda i:(sum(cts[a]**2 for a in pool[i]),tie[i]),default=-1)
            assert w==v==(order[full] if order else -1) and l<=h
            y0.append(100*y[w][0] if w>=0 else 0)
            yp.append(100*y[p][0] if p>=0 else 0)
            ye.append(100*y[e][0] if e>=0 else 0)
            count.update(dict(saved=n-l,extra=h-l,checks=d,pair_checks=c))
        for name,b in [('full',y0),('pairwise',yp)]:
            rows.append(dict(candidates=m,refs=n,base_rule=name,**count,
                wins=sum(i>j for i,j in zip(ye,b)),losses=sum(i<j for i,j in zip(ye,b)),**calc(ye,b)))
    write(D/'certificates.csv',rows)

def route(z,rank,rule,k):
    cache={}
    def check(i):
        if i not in cache:cache[i]=z[i][k]
        return cache[i]
    def stage(n):
        s=scores(z[:n])
        order=sorted(s,key=lambda i:-round(s[i][rank],12))
        return choose(order,check)[0]
    if rule!='full':
        p=stage(4)
        if p>=0 and cache[p]==1:
            x=set(z[p][2])
            rest={a for i,v in enumerate(z[:4]) if i!=p and v[1] for a in v[2]}
            if rule=='pass' or (x and len(rest&x)*2>=len(x)):
                return p,4,list(cache)
    return stage(len(z)),len(z),list(cache)

def run(source):
    tasks=collect(source)
    calc=stats([r for r,t,z,y in tasks])
    if source=='prior':fixed(tasks,calc)
    rows=[]
    for mode,k in [('old',4),('clean',5)]:
        data={}
        for rule in ['full','pass','supported']:
            for rank in ['ht','omit','ptv']:
                vec=[]
                for r,t,z,y in tasks:
                    a=[x for x in z if x[0]]
                    p,n,checks=route(a,rank,rule,k)
                    vec.append((100*y[p][0] if p>=0 else 0,sum(x[3] for x in a[:n]),n,len(checks),
                                sum(y[i][2] for i in checks),sum(x[6] for x in a[:n])))
                data[rule+'_'+rank]=list(zip(*vec))
        for key,(a,tok,n,c,sec,mask) in data.items():
            def avg(v):return round(sum(v)/len(v),4)
            for ref in ['full_ht','full_omit','pass_ht']:
                b,bt,*_=data[ref]
                rows.append(dict(mode=mode,method=key,baseline=ref,passed=sum(a)//100,length=avg(tok),
                    saved_pct=round(100*(1-sum(tok)/sum(bt)),4),calls=avg(n),queries=avg(c),
                    eval_sec=avg(sec),mask=avg(mask),wins=sum(i>j for i,j in zip(a,b)),
                    losses=sum(i<j for i,j in zip(a,b)),**calc(a,b)))
    write(D/(source+'_budget.csv'),rows)
if __name__=='__main__':
    run('fresh')
    run('prior')
