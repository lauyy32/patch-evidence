"""Post-outcome accounting, holding every decision fixed. No fitting or policy selection."""
import sys,collections
from pathlib import Path
from meter import rows,here
from replay import best
sys.path.insert(0,str(here.parent/'convergence'))
import evaluate,policy
def historical():
    first=collections.Counter()
    for g,r,t,x,y,f,z,c in evaluate.load():
        if g not in ('24','25'):continue
        ks=sorted({min(len(x),k) for k in (2,4,8)})
        a,k,_=policy.decide(x.__getitem__,y.__getitem__,.42287372078754054,schedule=ks)
        b,_,_=policy.decide(x.__getitem__,y.__getitem__,.42287372078754054,schedule=(len(x),))
        j=next((i for i,v in enumerate(x) if v is not None and y[i]==1),None)
        m=len(x) if j is None else j+1
        if j is None:j=b
        first.update(passed=int(j>=0 and z[j]),slots=m,tokens=sum(c[:m]),
                     reads=sum(v is not None for v in x[:m]),
                     gains=int(j>=0 and z[j] and not (b>=0 and z[b])),
                     harms=int(b>=0 and z[b] and not (j>=0 and z[j])))
        yield [bool(v is not None and w) for v,w in zip(x,z)],a,k,b
    print('Historical first green (slot cache only)',dict(first))
    import csv
    with (here.parent/'convergence/budgets.csv').open() as f0:
        options={row['k']:row for row in csv.DictReader(f0) if row['k'].isdigit()}
    options['first']=dict(tokens=first['tokens'],passed=first['passed'],checks=first['reads'])
    result=best(list(options),{k:int(v['tokens']) for k,v in options.items()},297866024,
                {k:int(v['passed']) for k,v in options.items()})
    _,left,right,p=result
    print('Extended token mixture',result,'reads',
          p*int(options[left]['checks'])+(1-p)*int(options[right]['checks']))
def field():
    for r,x,y in zip(*(rows(here/(f+'.jsonl')) for f in ['lock','accept','remainder'])):
        assert x['id']==y['id']==r['id']
        ok={k for k,v in dict(x['checks'],**y['checks']).items() if v['code']==0}
        a,k,_=r['plans']['main']
        yield [s['key'] in ok for s in r['slots']],a,k,r['plans']['k8'][0]
def audit(data):
    counts=collections.Counter()
    for z,a,k,b in data:
        ya=a>=0 and z[a]
        yb=b>=0 and z[b]
        assert ya<=any(z[:k])<=any(z)
        counts['n']+=1
        counts['main']+=ya
        counts['full']+=yb
        counts['available']+=any(z)
        counts['at_stop']+=any(z[:k])
        if any(z) and not ya:
            kind='selection' if any(z[:k]) else 'later'
            counts[kind]+=1
            counts[kind+('_harm' if yb else '_both_miss')]+=1
    assert counts['available']-counts['main']==counts['selection']+counts['later']
    return counts
if __name__=='__main__':
    for dataset in (historical,field):
        z=audit(dataset())
        print(dataset.__name__,dict(z))
