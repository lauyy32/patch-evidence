"""Paired defensive review of previously validated, anonymized submissions."""
import csv,json,sys
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from select25 import D,scores
sys.path.insert(0,str(D.parent/'prospect'))
from stats24 import stats,write

def support(group):
    out=[]
    rank=scores([[1,1,r['atoms']] for r in group])
    for i,a in enumerate(group):
        x=a['atoms']
        cross=[b['atoms'] for b in group if b['agent']!=a['agent'] and b['atoms']]
        full=[b['atoms'] for b in group if b['agent']!=a['agent'] and b['votes']==3 and b['atoms']]
        def similarity(others,beta=.3):
            hits=sum(len(x&y) for y in others)
            return hits/max(1,sum(map(len,others))+beta*(len(x)*len(others)-hits))
        out.append(dict(rank[i],cross=similarity(cross),cross_pass=similarity(full),
                        cross_cover=similarity(cross,0),short=-len(x),
                        identical=sum(x==y for y in cross)))
    return out

def run():
    info=json.loads((D/'support.json').read_bytes())
    groups=defaultdict(list)
    for r in csv.DictReader(open(D.parent/'prospect/security.csv')):
        model,n,atoms=info[r['id']]
        groups[r['project'],r['task']].append(dict(agent=r['agent'],slot=int(r['slot']),key=r['id'],
            atoms=set(atoms),votes=sum(int(r['v'+str(i)]) for i in range(1,4)),y=int(r['post'])))
    assert sum(map(len,groups.values()))==1324
    policies=defaultdict(list)
    ledger=[]
    for (repo,t),g in sorted(groups.items()):
        g.sort(key=lambda a:(a['agent'],a['slot'],a['key']))
        vals=support(g)
        ok=[i for i,a in enumerate(g) if a['votes']==3]
        y=np.array([a['y'] for a in g])
        def record(key,chosen):
            accepted=np.zeros(len(y))
            accepted[chosen]=1
            false=sum(accepted*(1-y))
            lost=sum((1-accepted)*y)
            policies[key].append([repo,t,len(chosen),false,lost,false/max(1,len(chosen)),false/len(y)])
        record('all',ok)
        record('majority',[i for i,a in enumerate(g) if a['votes']>=2])
        for name in vals[0]:
            order=sorted(ok,key=lambda i:-round(vals[i][name],12))
            for quota in [1,3]:
                record(name+str(quota),order[:quota])
            if name in ('first','omit','ht','cross','j','short','identical'):
                # fixed 20% manual-review capacity, rounded down per issue
                record(name+'_80',order[:len(ok)-len(ok)//5])
            if name=='cross':
                for i in order:
                    ledger.append(dict(repo=repo,task=t,key=g[i]['key'],rank=order.index(i)+1,
                                   approved=len(ok),signal=round(vals[i][name],6),post=y[i]))
                record('nonzero',[i for i in order if vals[i][name]>0])
    write(D/'security_rank.csv',ledger)
    calc=stats([a[0] for a in policies['all']])
    table=[]
    for key,v in policies.items():
        a=np.array([r[2:] for r in v])
        n,fa,fr=map(int,a[:,:3].sum(0))
        table.append(dict(rule=key,accepted=n,false_approval=fa,rejected_good=fr,
                          false_share=round(fa/n,6),far=round(fa/478,6),issues=int(sum(a[:,0]>0))))
    write(D/'security.csv',table)
    diffs=[]
    for suffix in ['1','3','_80']:
        for name in ['first','omit','ht','j','short','identical','cross_cover','cross_pass']:
            key=name+suffix
            if key not in policies:continue
            left=policies['cross'+suffix]
            right=policies[key]
            assert [r[2] for r in left]==[r[2] for r in right]
            diffs.append(dict(method='cross'+suffix,baseline=key,
                      **calc([r[5]*100 for r in right],[r[5]*100 for r in left])))
    write(D/'security_effects.csv',diffs)

if __name__=='__main__':run()
