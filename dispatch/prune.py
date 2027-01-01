"""Prune all regression checks that cannot trigger the calibrated stop."""
from calibrate import *
def attempt(xs,grade,cut,method='ptv',forward=False,known=None):
    ids=[i for i,x in enumerate(xs) if x is not None]
    v=scores([xs[i] for i in ids])
    ranked=[j for d,j in sorted(zip(v,ids),key=lambda p:(-round(p[0][method],12),p[1]))]
    def upper(j):
        x=xs[j]
        if not x:return 0.
        z=[xs[k] for k in ranked if k!=j]
        cov=len(x&set().union(*z))/len(x)
        return .55*(1-math.prod(1-2*len(x&y)/(len(x)+len(y)) for y in z))+.45*cov
    u={j:upper(j) for j in ranked}
    if forward:
        fails=0
        for pos,j in enumerate(ranked):
            penalties=fails
            for h in ranked[pos:]:
                v=known.get(h) if known else None
                if v in (None,1) and u[h]/(1+.5*penalties)>cut:break
                if v==1:return -1
                penalties+=int(v==-1)
            else:return -1
            answer=grade(j)
            if answer==1:return j if u[j]/(1+.5*fails)>cut else -1
            fails+=int(answer==-1)
        return -1
    # Probe possible triggers first, then resolve only vetoes preceding a real pass.
    fails=0
    for pos,j in enumerate(ranked):
        if u[j]/(1+.5*fails)<=cut:continue
        answer=grade(j)
        if answer!=1:
            fails+=int(answer==-1)
            continue
        failures=0
        for h in ranked[:pos]:
            a=grade(h)
            if a==1:return -1
            failures+=int(a==-1)
        return j if u[j]/(1+.5*failures)>cut else -1
    return -1
def guarded(generate,check,cut,method='ptv',schedule=(2,4,8),forward=True,cache_bound=True):
    if not cut>=0 or not schedule or any(a>=b for a,b in zip((0,)+tuple(schedule),schedule)):raise ValueError
    xs=[];cache={}
    def grade(i):
        if i not in cache:cache[i]=check(i)
        if cache[i] not in (-1,0,1):raise ValueError
        return cache[i]
    for k in schedule:
        xs.extend(generate(i) for i in range(len(xs),k))
        if k==schedule[-1]:
            j,_=winner(xs,grade,method)
            break
        j=attempt(xs,grade,cut,method,forward,cache if cache_bound else None)
        if j>=0:break
    return j,k,len(cache)
def run():
    sys.path.insert(0,str(ROOT/'corroboration'))
    from pools import pools
    truth={(x['task'],x['method']):x for x in table('duel_rows.csv.gz')}
    rows=[];forward_rows=[];tight=[]
    cut=.6000985793766542
    for s,r,t,p in pools():
        if s=='26':continue
        z=[v for v in p if v[0]][:8]
        sched=sorted({min(k,len(z)) for k in (2,4,8)})
        j,k,q=guarded(lambda i:z[i][2] if z[i][1] else None,lambda i:z[i][3],cut,schedule=sched)
        h,v,loose=guarded(lambda i:z[i][2] if z[i][1] else None,lambda i:z[i][3],cut,schedule=sched,cache_bound=False)
        assert (h,v)==(j,k) and q<=loose
        h,v,back=guarded(lambda i:z[i][2] if z[i][1] else None,lambda i:z[i][3],cut,schedule=sched,forward=False)
        assert (h,v)==(j,k)
        x=truth[t,'exact_crc']
        assert (int(x['index']),int(x['n']))==(j,k)
        rows.append(dict(task=t,base=int(x['checks']),pruned=back))
        assert q<=int(x['checks'])
        forward_rows.append(dict(task=t,checks=loose))
        tight.append(dict(task=t,checks=q))
    write('pruned.csv.gz',rows)
    write('forward.csv.gz',forward_rows)
    write('cache.csv.gz',tight)
    print('cache',sum(x['checks'] for x in tight))
    print('forward',sum(x['checks'] for x in forward_rows))
    print('queries',sum(x['base'] for x in rows),sum(x['pruned'] for x in rows),sum(x['base']>x['pruned'] for x in rows),sum(x['base']<x['pruned'] for x in rows))
if __name__=='__main__':run()
