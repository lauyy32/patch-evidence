"""On the same strong slots and regression calls, compare deployable controllers."""
from calibrate import *
from report import compare
def run():
    sys.path[:0]=[str(ROOT/'corroboration'),str(ROOT/'transfer')]
    import activity,pools,importlib.util
    spec=importlib.util.spec_from_file_location('legacy',ROOT/'transfer/controller.py')
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    tok=activity.load();cal=[];groups=defaultdict(list);cost=defaultdict(Counter);rows=[]
    for stage,r,t,p in pools.pools(True):
        x=[u[2] if u[1] else None for u in p if u[0]][:8]
        z=[u for u in p if u[0]][:8]
        trace=[]
        for k in (2,4,8):
            j,c=winner(x[:k],lambda i:z[i][3],'ptv')
            trace.append((c,int(z[j][4]) if j>=0 else 0))
        cal.append((r.lower(),trace[-1][1],trace[:-1]))
    cut=threshold(cal,.04)
    for stage,r,t,p in pools.pools():
        if stage=='26':continue
        z=[(u,f[18]) for u,f in zip(p,tok[t]) if u[0]][:8]
        def gen(i):return z[i][0][2] if z[i][0][1] else None
        def check(i):return z[i][0][3]
        j,k,cache=old.adaptive(gen,check,len(z))
        methods={'legacy':(j,k,len(cache))}
        sched=sorted({min(v,len(z)) for v in [2,4,8]})
        methods['exact_crc']=adaptive(gen,check,cut,schedule=sched)
        methods['full']=adaptive(gen,check,math.inf,schedule=[len(z)])

        record={}
        for m,(i,n,q) in methods.items():
            tok_used=sum(x[1] for x in z[:n])
            record[m]=int(z[i][0][4]) if i>=0 else 0
            cost[m].update(tokens=tok_used,queries=q,generated=n)
            rows.append(dict(repo=r,task=t,method=m,index=i,n=n,checks=q,tokens=tok_used,ok=record[m]))
        groups[r].append(record)
    write('duel_rows.csv.gz',rows)
    write('duel.csv',[dict(**compare(groups,'exact_crc',m),**cost[m],
         saved=round(100*(1-cost[m]['tokens']/cost['full']['tokens']),4)) for m in methods])
    print('cut',repr(cut))
if __name__=='__main__':run()
