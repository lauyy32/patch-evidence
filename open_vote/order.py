"""Exploratory call order and counterfactual witness audit on the same eight-slot decision."""
from replay import *
from refine import tests
from collections import Counter

def reorder(callbacks,h,order):
    """Priority stays canonical even if requests arrive out of order."""
    n=len(h)
    assert len(callbacks)==n and sorted(order)==list(range(n))
    p=[(n-1)*F(str(x)) for x in h]
    observed={}
    stops={}
    for i,j in enumerate(order,1):
        observed[j]=callbacks[j]()
        known=sorted(observed)
        rows=[observed[b] for b in known]
        pri=[p[b] for b in known]
        a,_=state(rows,pri)
        if a<0:continue
        # Tighten, never loosen, the test for unseen candidates with earlier tie priority.
        rest=[p[b]+F(int(b<known[a]),10**15) for b in order[i:]]
        why=tests(rows,pri+rest)
        if why in ['cover','unit_new','atoms','classes','full']:
            stops.setdefault('refined',(known[a],i))
            if why in ['cover','unit_new','full']:
                stops.setdefault('cover',(known[a],i))
                return stops
    return {'cover':(-1,n),'refined':(-1,n)}

def main():
    z=list(inputs('paid'))
    pred=load(ROOT.parent/'arbitration'/'paid_pred.gz')
    with gzip.open(ROOT/'decisions.csv.gz','rt') as f:
        targets={(r['task'],int(r['rotation'])):int(r['slot']) for r in csv.DictReader(f)
            if r['group']=='paid' and r['plan']=='eight' and r['method']=='prior_full'}
    result=[]
    for k,t,h,tag,y,repo in z:
        ext=[item['usd'] for task,_,_,_,item,_ in z if pred[task]['fold']!=pred[k]['fold']]
        avg=np.asarray(ext).reshape(-1,8,5).mean((0,2))
        rank=schedule(h)['eight']
        cheap=sorted(range(8),key=lambda i:avg[rank[i]])
        orders={'strength':list(range(8)),'cheap':cheap,'leader_then_cheap':[0]+[j for j in cheap if j!=0]}
        for j in range(5):
            ix=[5*a+j for a in rank]
            for name,o in orders.items():
                st=reorder([lambda a=a:t[a] for a in ix],[h[i] for i in rank],o)
                for method,(a,n) in st.items():
                    assert (ix[a] if a>=0 else -1)==targets[k,j]
                    result.append(dict(task=k,repo=repo,rotation=j,order=name,method=method,calls=n,
                              usd=sum(y['usd'][ix[q]] for q in o[:n])))
    write(ROOT/'orders.csv',result)
    effects=[]
    calc=boot([r[-1] for r in z])
    for name in orders:
        for m in ['cover','refined']:
            for metric in ['usd','calls']:
                def rate(label,method):
                    return np.array([r[metric] for r in result if r['order']==label and r['method']==method]).reshape(-1,5).mean(1)
                v=rate(name,m)
                ref=rate('strength','refined')
                effects.append(dict(order=name,method=m,metric=metric,mean=v.mean(),**calc(ref-v)))
    write(ROOT/'order_effects.csv',effects)

if __name__=='__main__':main()
