"""Best expected success under the same generation budget for task-independent K."""
from evaluate import *
import numpy as np

def best(a):
    # Last column is adaptive, columns 0..7 correspond to fixed K.
    # The LP has a single budget plus normalization, so a vertex uses <=2 K's.
    y,t,q=a.transpose(2,0,1)
    scores=[];mix=[]
    for i in range(8):
        scores.append(np.where(t[:,i]<=t[:,-1],y[:,i],-np.inf))
        mix.append((i,i,np.zeros(len(a))))
        for j in range(i+1,8):
            p=(t[:,-1]-t[:,i])/np.maximum(1,t[:,j]-t[:,i])
            scores.append(np.where((p>=0)&(p<=1),y[:,i]+p*(y[:,j]-y[:,i]),-np.inf))
            mix.append((i,j,p))
    ix=np.array(scores).argmax(axis=0)
    i,j,p=mix[ix[0]]
    return np.max(scores,axis=0),i,j,p[0]

def run():
    rows=base.table('rows.csv.gz')
    plans=[x for x in rows if x['view']=='main' and x['mode']=='aligned' and x['kernel']=='ptv']
    data={(r,t):x for x in plans for r,t in [(x['repo'],x['task'])]}
    groups=collections.defaultdict(list)
    for g,r,t,x,y,f,z,c in load():
        if g=='dev':continue
        opts=[]
        for k in range(1,9):
            j,n,q=policy.decide(x.__getitem__,y.__getitem__,math.inf,[min(k,len(x))])
            opts.append((int(j>=0 and z[j]),sum(c[:n]),len(q)))
        opts.append(tuple(map(int,data[r,t]['continuous'].split('/')[2:5])))
        groups[r].append(opts)
    a=np.array([np.sum(v,axis=0,dtype=np.int64) for r,v in sorted(groups.items())])
    sums=a.sum(axis=0)
    y,i,j,p=best(sums[None])
    assert len(groups)==719 and sum(map(len,groups.values()))==1124
    # A supporting line at the optimum. No independent mixture can exceed it.
    h=sums[j]-sums[i]
    assert h[1]>0 and all((r[0]-sums[i,0])*h[1]<=(r[1]-sums[i,1])*h[0] for r in sums[:-1])
    avg=sums[i]+p*h
    assert avg[2]<=sums[-1,2]
    base.write('budgets.csv',[dict(k=i+1 if i<8 else 'adaptive',passed=w,tokens=t,checks=q)
                    for i,(w,t,q) in enumerate(sums)])
    rng=np.random.default_rng(2801);diff=[]
    n=np.array([len(v) for r,v in sorted(groups.items())])
    for _ in range(100):
        idx=rng.integers(len(a),size=(100,len(a)))
        v=a[idx].sum(axis=1)
        diff.extend(100*(v[:,-1,0]-best(v)[0])/n[idx].sum(axis=1))
    lo,hi=np.percentile(diff,[2.5,97.5])
    base.write('mixture.csv',[dict(left=i+1,right=j+1,p_right=round(p,8),
        expected_pass=round(avg[0],4),expected_queries=round(avg[2],4),tokens=sums[-1,1],
        gap=round(sums[-1,0]-avg[0],4),pp=round(100*(sums[-1,0]-avg[0])/1124,4),
        lo=round(lo,4),hi=round(hi,4))])
if __name__=='__main__':run()
