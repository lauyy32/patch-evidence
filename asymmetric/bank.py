"""Do the actual fixed-slate methods transfer to R20's larger 16-system bank?"""
import gzip
import sys
import json
import csv
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from replay import HERE,ROOT,save
from grade import write,estimate
from evidence import pools20, summarize
from pick import pick
from power import select


def export(path):
    with gzip.open(path/'multi.gz','rt') as f:
        for t,row in json.load(f).items():
            for name,runs in row['slots'].items():
                yield t,name,[v[0][2] if v[0][0] else None for v in runs]


def evaluate():
    data = defaultdict(dict)
    with gzip.open(HERE/'bank.jsonl.gz','rt') as f:
        for line in f:
            t,s,atoms = json.loads(line)
            data[t][s] = [(i,set(x)) for i,x in enumerate(atoms) if x is not None]
    truth = pools20('test')
    with open(ROOT/'selection/predictions.csv',encoding='utf8') as f:
        preds = {(r['task'],r['system']):r for r in csv.DictReader(f)}
    for (t,s),p in preds.items():
        ids,pool = zip(*data[t][s])
        peers = [data[t][q] for q in sorted(data[t]) if q!=s]
        calls = [lambda v=v:v[0][1] if v else None for v in peers]
        costs = [v[0][0]+1 if v else 5 for v in peers]
        g = truth[t,s]
        repo = g[0][0]['repo']
        y = {int(r['run']):v for r,v in g}
        assert set(ids)==set(y)
        out = dict(task=t,repo=repo,system=s,full=sum(costs))
        for key,mode,b in [('j','pair',1),('ht','micro',.3),('relaxed','relaxed',.3),
                           ('cover','micro',0),('tv','pair',.3),('sym','micro',1)]:
            i,k = pick(pool,calls,mode,b)
            out[key] = ids[i]
            out['calls_'+key] = sum(costs[:k])
            if key!='relaxed':
                assert i==pick(pool,calls,'full_pair' if mode=='pair' else 'full_micro',b)[0]
        for key in ['exact','pairwise','size']:
            i,k = select(pool,calls,key)
            out[key] = ids[i]
            out['calls_'+key] = sum(costs[:k])
        cnt = Counter(e for v in peers if v for e in v[0][1])
        score = [sum(cnt[e]**2 for e in a) for a in pool]
        from pick import ranks
        rank = ranks(pool)
        win = max(range(len(ids)),key=lambda i:(score[i],rank[i]))
        assert out['exact']==out['pairwise']==out['size']==ids[win]
        assert out['ht']==out['relaxed']
        out.update({k:int(p[k]) for k in ('consensus','panel','panel_sim')})
        out['trained'] = int(p['full'])
        yield out,(t,repo,{k:y[out[k]] for k in ['consensus','panel','trained','panel_sim','j','ht','tv','cover','sym','exact']})


def main():
    if len(sys.argv)>1:
        save('bank.jsonl.gz',export(Path(sys.argv[1])))
    rows,choices = zip(*evaluate())
    assert len(rows)==1295 and sum(x['full'] for x in rows)==20181
    write('bank_picks.csv',rows)
    combos = [(k,'consensus') for k in ['j','ht','exact','cover','tv','sym']]
    combos += [(a,b) for a in ['ht','exact'] for b in ['panel','panel_sim','trained','cover']]
    write('bank_quality.csv',summarize('bank',choices,combos+[('ht','exact')]))
    tasks = sorted({(r['task'],r['repo']) for r in rows})
    compare = estimate([repo for _,repo in tasks])
    def values(k):
        return [np.mean([x[k] for x in rows if x['task']==t]) for t,_ in tasks]
    costs = []
    for method,baselines in [('ht',['full','relaxed','j']),('exact',['full','size','pairwise','j','cover'])]:
        for b in baselines:
            a = 'calls_'+method
            c = 'full' if b=='full' else 'calls_'+b
            costs.append(dict(method=method,reference=b,saved=sum(x[c]-x[a] for x in rows),
                              **compare(values(c),values(a))))
    write('bank_cost.csv',costs)


if __name__=='__main__':
    main()
