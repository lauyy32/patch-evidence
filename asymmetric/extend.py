"""Compare squared-support bounds for the same election, in the same vote order."""
from collections import defaultdict,Counter
from itertools import product
import gzip
import json
from power import limit,select
from replay import HERE, SPLITS, read, save
from grade import estimate,write

RULES = ['exact','pairwise','size','separate']


def verify():
    sets = [{i for i in range(3) if v>>i&1} for v in range(8)]
    for a,b,x in product(sets,repeat=3):
        for seen in [[x],[a,b,x]]:
            c = Counter(e for s in seen for e in s)
            def gap(d):
                return sum(d[e]**2 for e in b)-sum(d[e]**2 for e in a)
            best = max(gap(c+Counter(y)+Counter(z))-gap(c) for y,z in product(sets,repeat=2))
            exact,pw,size,sep = [limit(a,b,c,seen,2,rule) for rule in RULES]
            assert best==exact<=pw<=size and exact<=sep


def decisions():
    with gzip.open(HERE/'decisions.jsonl.gz','rt') as f:
        current = None
        for line in f:
            sp,t,repo,plan,idx,refs,chosen,y,calls,usd = json.loads(line)
            if plan!='fixed':
                continue
            if sp!=current:
                current = sp
                atoms = read('open_vote/'+sp+'.gz')
                slots = read('arbitration/'+sp+'_slots.gz')
            row = slots[t]
            sets = [set(x) if ok else None for ok,x in zip(row['valid'],atoms[t])]
            valid = [j for j in idx if sets[j] is not None]
            pool = [sets[j] for j in valid]
            n = {k:calls[k] for k in ('full','j','ht','cover')}
            for method in RULES:
                win,n[method] = select(pool,[lambda j=j:sets[j] for j in refs],method)
                assert (valid[win] if valid else -1)==chosen['omit']
            assert n['exact']<=n['pairwise']<=n['size']<=n['full']
            assert n['exact']<=n['separate']
            cost = {}
            if sp=='paid':
                for k,v in n.items():
                    cost[k] = round(sum(row['usd'][j] for j in idx+refs[:v]),10)
            yield sp,t,repo,idx[0],refs[0],chosen['omit'],n,cost


def report():
    sums = defaultdict(Counter)
    with gzip.open(HERE/'power.jsonl.gz','rt') as f:
        for line in f:
            sp,t,repo,_,_,_,counts,cost = json.loads(line)
            for field,values in [('calls',counts),('usd',cost)]:
                sums[sp,field,t,repo].update(values)
    rows = []
    for sp,field in sorted(set(k[:2] for k,v in sums.items() if v)):
        keys = sorted(k for k in sums if k[:2]==(sp,field))
        compare = estimate([k[-1] for k in keys])
        for ctrl in ['full','separate','size','pairwise','j','ht','cover']:
            def avg(key):
                return [sums[k][key]/40 for k in keys]
            rows.append(dict(split=sp,metric=field,reference=ctrl,**compare(avg(ctrl),avg('exact'))))
    write('power.csv',rows)


if __name__=='__main__':
    verify()
    save('power.jsonl.gz', decisions())
    report()
