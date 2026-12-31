"""Cross-repository fits, selectors, last-call policies and grade-free predictions."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import sys,hashlib,itertools
from pathlib import Path
import numpy as np
from archive import load,dump,ROOT
from cspa import evidence,features,heads,decide,router_fit,action,at

SHARED=['opus-5','gpt-5.6-sol','glm-5.2','deepseek-v4-pro','mimo-v2.5-pro','minimax-m3','qwen3.6-27b','qwen3.6-35b-a3b']
def sw(names):
    return ['swelike-py/'+x for x in names.split()]
SPRING=sw('claude-opus-5-high-tools-2026 gpt-56-sol-medium-tools-2026 glm-52-fix ds-v4-pro-or mimo-v2.5-pro minimax-m3-tools-2026 qwen-36-27b qwen-36-moe-35b')
PAID=sw('claude-opus-4-8-xhigh-tools-2026 claude-opus-4-8-tools-2026 claude-sonnet-4-6-tools-2026 gpt-55-2026-04-23-medium-tools-2026 gpt-55-2026-04-23-xhigh-tools-2026 gemini-31-pro-preview-tools glm-51-tools-no-demo deepseek-v4-pro-tools-no-demo')

def ordered(t,names):
    return [z for a in names for z in t['slots'][a]]

def labels(t,names,y):
    return np.array([y[z[2]]*z[0][0] for z in ordered(t,names)])

def design(n):
    idx=np.array([[5*i+m for m in range(5) if m!=j]+[5*a+j]
        for i,j,a in itertools.product(range(n),range(5),range(n))])
    return idx

def material(t,names):
    return evidence([z[0] for z in ordered(t,names)])

def fold(repo,k):
    return int(hashlib.sha256(('cspa21/'+repo).encode()).hexdigest(),16)%k

def concat(rows):
    return tuple(np.concatenate([r[j] for r in rows]) if j!=2 else
        {k:np.concatenate([r[j][k] for r in rows]) for k in rows[0][j]} for j in range(4))

def part(d,sel):
    return tuple({k:w[sel] for k,w in t.items()} if i==2 else t[sel] for i,t in enumerate(d))

def train(items,ys,names,ev,paid):
    n=len(names)
    idx=design(n)
    y=np.stack([labels(t,names,ys) for t in items.values()])
    costs=np.array([[z[1][0] if paid else 1. for z in ordered(t,names)] for t in items.values()])
    assert (costs>0).all()
    unit=costs.reshape(-1,n,5).mean((0,2))
    repos=np.array([t['repo'] for t in items.values()])
    perf=y.reshape(-1,n,5).mean(2)
    hist=perf.mean(0)
    # Exclude the whole target repository from its source prior.
    rows=[features(ev[k],idx,idx//5,perf[repos!=r].mean(0)) for k,r in zip(items,repos)]
    data=concat(rows)
    del rows
    y=y[:,idx].reshape(-1,5)
    split=np.repeat([fold(r,3) for r in repos],len(idx))
    net={m:np.zeros(len(y)) for m in ('cspa','direct')}
    for f in range(3):
        sel=split==f
        models=heads(data[0][~sel],data[1][~sel],y[~sel])
        q=decide(part(data,sel),models)
        for m in net:
            net[m][sel]=at(y[sel],q[m])-at(y[sel],q['incumbent'])
    routers={m:router_fit(data[3],t,unit) for m,t in net.items()}
    models=heads(data[0],data[1],y)
    return hist,models,routers

def mixed(rank):
    return np.array([[5*i+j for i in rank[:5]] for j in range(5)])

def predict(ev,fit):
    hist,models,routers=fit
    rank=np.argsort(-hist,kind='stable')
    n=len(hist)
    idx=design(n)
    data=features(ev,idx,idx//5,hist)
    q=decide(data,models)
    p=int(rank[0])
    start=p*5*n
    table={}
    def save(name,ids,pick):
        # Encode action by row in design. Negative rows mean a four-slot stop.
        table[name]=[ids.tolist(),pick.tolist()]
    for method,choice in q.items():
        save('all_'+method,np.arange(len(idx)),choice)
    def group(name,ids):
        stop=ids<0
        ix=np.where(stop,-ids-1,ids)
        for k in ('cspa','direct','center','equal','priority','coverage','shared','free_old'):
            save(name+'_'+k,ids,np.where(stop,q['incumbent'][ix],q[k][ix]))
    first=start+np.arange(5)*n
    group('repeat',first+p)
    group('fixed',first+rank[1])
    save('stop',-first-1,q['incumbent'][first])
    for m,policy in routers.items():
        ids=[]
        for r in first:
            a=action(data[3][r:r+n],policy)
            ids.append(r+a if a>=0 else -r-1)
        group('route' if m=='cspa' else 'scalar',np.array(ids))
    mix=mixed(rank)
    _,_,base,_=features(ev,mix,mix//5,hist)
    for k in ('center','priority','coverage'):
        save('mix_'+k,np.arange(5),base[k])
    return table

def forecasts(path,tag):
    paid=tag=='paid'
    names=PAID if paid else SPRING
    histdata=load(path/'spring.gz')
    y=load(path/'spring_y.gz')
    ev={k:material(t,names) for k,t in histdata.items()}
    result={}
    for f in range(5 if paid else 1):
        trainset={k:t for k,t in histdata.items() if not paid or fold(t['repo'],5)!=f}
        fit=train(trainset,y,names,ev,paid)
        target=({k:t for k,t in histdata.items() if k not in trainset} if paid else load(path/(tag+'.gz')))
        assert not set(trainset)&set(target)
        if tag!='overlap':
            assert not {t['repo'] for t in trainset.values()}&{t['repo'] for t in target.values()}
        for k,t in target.items():
            ans=predict(ev[k] if paid else material(t,SHARED),fit)
            result[k]=dict(repo=t['repo'],lang=t['lang'],fold=f,history=fit[0].tolist(),table=ans)
        print(tag,f,len(target),fit[0].round(3),flush=True)
    dump(path/(tag+'_pred.gz'),result)

if __name__=='__main__':
    for tag in sys.argv[2:]:
        forecasts(Path(sys.argv[1]),tag)
