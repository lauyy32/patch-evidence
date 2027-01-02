"""Aligned historical comparisons. Thresholds calibrated without any target repository."""
from pathlib import Path
import sys,math,collections
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/f) for f in ('dispatch','corroboration')]
import base,activity,pools,calibrate,policy
from statistics import mean
from fractions import Fraction
base.D=D

def load():
    tok=activity.load()
    out=[]
    for dev in [True,False]:
        for g,r,t,p in pools.pools(dev):
            if g=='26':continue
            z=[(v,c[18]) for v,c in zip(p,tok[t]) if v[0]][:8]
            out.append((g,r.lower(),t,[v[2] if v[1] else None for v,c in z],
                        [v[3] for v,c in z],[v[5] for v,c in z],
                        [int(v[4]) for v,c in z],[c for v,c in z]))
    return out

def grid(records,points):
    # Solve the discrete monotone envelope under strict >.
    # At a reachable bad stop with interval [lo,c), use its last grid point.
    from bisect import bisect_left
    crit=collections.defaultdict(list)
    for r,y,z in records:
        lo=0;last=-1
        for c,b in z:
            if y and not b and c>lo:
                j=bisect_left(points,c)-1
                if j>=0 and points[j]>=lo:last=max(last,j)
            lo=max(lo,c)
        crit[r].append(last)
    for j,p in enumerate(points):
        cost=sum(Fraction(sum(v>=j for v in row),len(row)) for row in crit.values())
        if 25*(1+cost)<=len(crit)+1:return p
    return math.inf

def evaluate(data):
    totals=[];pairs=[];output=[]
    for kernel,mode in [('ptv','aligned'),('ptv','legacy'),('ao','review1'),('ao','aligned'),('ao','legacy')]:
        items=[]
        for g,r,t,x,y,f,z,c in data:
            n=len(x)
            states={k:policy.order(x[:k],kernel,mode) for k in {min(j,n) for j in (2,4,5,6,7,8)}}
            items.append((g,r,t,x,y,f,z,c,states))
        cases=[('main',('dev',),('24','25'),False)]
        if kernel=='ptv':
            cases.extend([('function25',('24',),('25',),True),('function24',('25',),('24',),True)])
        for cohort,source,target,func in cases:
            records=[];test=[]
            for g,r,t,x,y,f,z,c,states in items:
                if g not in source+target:continue
                tiers=f if func else y
                ns=sorted({min(len(x),i) for i in [2,4,8]})
                if g in source:
                    trace=[]
                    for k in ns:
                        i,h=policy.scan(states[k],tiers.__getitem__)
                        trace.append((h,z[i] if i>=0 else 0))
                    records.append((r,trace[-1][1],trace[:-1]))
                else:test.append((r,t,x,tiers,z,c,states,ns))
            repos={r for r,_,_ in records}
            assert not repos & {row[0] for row in test}
            cut=calibrate.threshold(records,.04)
            options={'full':(8,math.inf),'continuous':(0,cut)}
            if kernel=='ptv':
                options.update({f'fixed{i}':(i,math.inf) for i in (4,5,6,7)})
                options['uniform250']=(0,grid(records,[j/249 for j in range(250)]))
                vals=sorted({c for r,y,z in records for c,v in z})
                sample=sorted({vals[int(i*(len(vals)-1)/249)] for i in range(250)})
                options['empirical250']=(0,grid(records,sample))
            for r,t,x,tiers,z,c,states,ns in test:
                decisions={}
                for name,(fixed,threshold) in options.items():
                    sch=[min(len(x),fixed)] if fixed else ns
                    def run(prune):
                        return policy.decide(x.__getitem__,tiers.__getitem__,threshold,sch,kernel,mode,prune,states)
                    i,k,queries=run(True)
                    j,l,raw=run(False)
                    assert (i,k)==(j,l) and set(queries)<=set(raw)
                    decisions[name]=(i,k,int(i>=0 and z[i]),sum(c[:k]),len(queries),len(raw))
                output.append(dict(view=cohort,kernel=kernel,mode=mode,repo=r,task=t,
                    **{m:'/'.join(map(str,v)) for m,v in decisions.items()}))
            rows=output[-len(test):]
            def values(m):return [list(map(int,x[m].split('/'))) for x in rows]
            full=values('full');control=values('continuous')
            for name,(_,thr) in options.items():
                cur=values(name)
                by=collections.defaultdict(list)
                for row,v,w in zip(rows,cur,full):by[row['repo']].append(int(v[2]<w[2]))
                a=sum(x[3] for x in cur);b=sum(x[3] for x in full)
                totals.append(dict(view=cohort,kernel=kernel,mode=mode,method=name,cut=thr,
                    cal_repos=len(repos),repos=len(by),n=len(cur),passed=sum(x[2] for x in cur),
                    gains=sum(x[2]>y[2] for x,y in zip(cur,full)),harms=sum(map(sum,by.values())),
                    regret_pct=round(100*mean(mean(z) for z in by.values()),4),
                    slots=sum(x[1] for x in cur),tokens=a,saved_pct=round(100*(1-a/b),4),
                    queries=sum(x[4] for x in cur),unpruned=sum(x[5] for x in cur),
                    stop_changes_vs_continuous=sum(x[1]!=y[1] for x,y in zip(cur,control))))
                grp=collections.defaultdict(list)
                for row,x,y in zip(rows,control,cur):grp[row['repo']].append(x[2]-y[2])
                pairs.append(dict(view=cohort,kernel=kernel,mode=mode,against=name,
                    won=sum(x[2]>y[2] for x,y in zip(control,cur)),lost=sum(x[2]<y[2] for x,y in zip(control,cur)),
                    **base.paired([(sum(v),len(v)) for r,v in sorted(grp.items())])))
    base.write('cost.csv',totals);base.write('paired.csv',pairs)
    base.write('rows.csv.gz',output)
if __name__=='__main__':evaluate(load())
