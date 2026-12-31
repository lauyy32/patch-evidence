"""Diagnostic reconstruction only. No threshold or source list was supplied."""
from collections import Counter
from itertools import product
import numpy as np
from replay import read, opened
from grade import write, estimate


def run():
    meta,slots,atoms = [read(k) for k in ('arbitration/paid_pred.gz','arbitration/paid_slots.gz','open_vote/paid.gz')]
    data = []
    sizes = Counter()
    repos = []
    for t in sorted(slots):
        m,v = meta[t],slots[t]
        repos.append(m['repo'])
        sets = [set(x) if ok else None for x,ok in zip(atoms[t],v['valid'])]
        for i,j in product(range(40),repeat=2):
            if sets[i] is not None and sets[j] is not None and v['y'][i] and not v['y'][j]:
                sizes[i//5==j//5,int(np.sign(len(sets[i])-len(sets[j])))] += 1
        costs = np.mean([row['usd'] for q,row in slots.items() if meta[q]['fold']!=m['fold']],
                        axis=0).reshape(8,5).mean(1)
        h = m['history']
        best = max(range(8),key=lambda i:h[i])
        cheap = sorted([i for i in range(8) if i!=best],key=lambda i:costs[i])
        d = Counter()
        for r in range(5):
            top = [5*best+(r+k)%5 for k in range(5)]
            for name,pre in [('repeat',[]),('two_sources',[5*i+r for i in cheap[:2]]),
                             ('one_source',[5*cheap[0]+(r+k)%5 for k in range(2)])]:
                group = pre+top[:5-len(pre)]
                for prior in [False,True]:
                    choice = opened(sets,group,h,prior)
                    for method in ('j','ht'):
                        w = choice[method]
                        d[name,prior,method] += int(w>=0 and v['y'][w])/5
                d[name] += sum(v['usd'][j] for j in group)/5
        data.append(d)
    calc = estimate(repos)
    rows = []
    for method,prior,name in product(['j','ht'],[False,True],['two_sources','one_source']):
        rows.append(dict(plan=name,prior=prior,method=method,usd=np.mean([x[name] for x in data]),
                         **calc([100*x[name,prior,method] for x in data],[100*x['repeat',prior,method] for x in data])))
    write('cheap.csv',rows)
    print('Within system (True) or across (False), size sign:',sizes)


if __name__=='__main__':
    run()
