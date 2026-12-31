"""Independent replay. Write individual decisions first, then grade."""
from collections import Counter
from itertools import combinations
import gzip
import json
from pathlib import Path
import numpy as np
from pick import BETA, F, pair, pick, ranks

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SPLITS = ('paid', 'multi', 'reserve')


def read(name):
    path = ROOT / name
    with (gzip.open if name.endswith('.gz') else open)(path, 'rt', encoding='utf8') as f:
        return json.load(f)


def save(name, rows):
    with open(HERE/name, 'wb') as f:
        with gzip.GzipFile(filename='', fileobj=f, mode='wb', mtime=0) as z:
            for row in rows:
                z.write((json.dumps(row, separators=(',', ':'))+'\n').encode())


def support(a, peers, power, beta, weights=None):
    counts = Counter()
    if weights is None:
        weights = [1]*len(peers)
    if not sum(weights):
        return 0
    for x, w in zip(peers, weights):
        for e in x:
            counts[e] += w
    mu = {e:(s/sum(weights))**power for e, s in counts.items()}
    h = sum(mu.get(e, 0) for e in a)
    return h/(sum(mu.values()) + beta*(len(a)-h)) if h else 0


def fixed(sets, target, order):
    valid = [i for i in target if sets[i] is not None]
    pool = [sets[i] for i in valid]
    calls = [lambda j=j: sets[j] for j in order]
    refs = [sets[j] for j in order if sets[j] is not None]
    rank = ranks(pool)
    n = len(pool)
    ids = range(n)
    def best(fn):
        return max(ids, key=lambda i:(fn(i), rank[i]), default=-1)

    h = [sum(len(a & x) for x in refs) for a in pool]
    mass = sum(map(len, refs))
    def micro(i, b):
        return F(10*h[i], 10*mass+b*(len(refs)*len(pool[i])-h[i])) if h[i] else 0

    chosen = dict(internal=best(lambda i:0), largest=best(lambda i:len(pool[i])),
                  j=best(lambda i:sum(pair(pool[i], x, 1) for x in refs)),
                  tv=best(lambda i:sum(pair(pool[i], x) for x in refs)),
                  macro_recall=best(lambda i:sum(pair(pool[i], x, 0) for x in refs)),
                  h15=best(lambda i:round(support(pool[i], refs, 1.5, .2), 10)),
                  omit=best(lambda i:sum(v*v for e, v in counts.items() if e in pool[i]))
                  if (counts := Counter(e for x in refs for e in x)) else best(lambda i:0))
    for b, name in [(0,'cover'),(1,'b1'),(2,'b2'),(3,'ht'),(5,'b5'),(10,'sym')]:
        chosen[name] = best(lambda i:micro(i, b))
    for name, fn in [('j',lambda i:sum(pair(pool[i], x, 1) for x in refs)),
                     ('ht',lambda i:micro(i, 3))]:
        chosen[name+'_slot'] = max(ids, key=fn, default=-1)
    used = {'full':len(order) if n else 0}
    for name, mode, beta, expected in [
            ('j','pair',1,'j'), ('tv','pair',BETA,'tv'), ('unit','unit',BETA,'tv'),
            ('ht','micro',BETA,'ht'), ('relaxed','relaxed',BETA,'ht'),
            ('cover','micro',0,'cover'), ('sym','micro',1,'sym')]:
        w, used[name] = pick(pool, calls, mode, beta)
        assert w == chosen[expected], (name, w, chosen)
    assert used['ht'] <= used['relaxed'] <= used['full']
    assert used['tv'] <= used['unit'] <= used['full']
    return {k:valid[v] if v >= 0 else -1 for k,v in chosen.items()}, used


def slate(order, r, plan):
    if plan.startswith('eight') or plan.startswith('five'):
        return [5*j+r for j in order[:8 if plan.startswith('eight') else 5]]
    cnt = {'three_prior':[3,1,1], '221_prior':[2,2,1], 'repeat':[5]}[plan]
    return [5*j+(r+q)%5 for j, m in zip(order,cnt) for q in range(m)]


def opened(sets, pool, history, prior):
    val = [i for i in pool if sets[i] is not None]
    rows = {}
    for i in val:
        a = sets[i]
        peers = [sets[j] for j in val if j != i]
        weights = [history[j//5] if prior else 1 for j in val if j != i]
        bias = history[i//5] if prior else 0
        js = [float(pair(a,x,1)) for x in peers]
        scores = dict(j=sum(js)/(len(pool)-1),
                      tv=sum(float(pair(a,x)) for x in peers)/(len(pool)-1),
                      wj=sum(w*s for w,s in zip(weights,js))/sum(weights) if sum(weights) else 0,
                      unweighted=support(a, peers, 1, .3))
        for name, p, b in [('ht',1,.3),('sym',1,1),('cover',1,0),('omit',2,0),('h15',1.5,.2)]:
            scores[name] = support(a, peers, p, b, weights)
        rows[i] = {k:round(v+bias,10) for k,v in scores.items()}
    return {k:max(val,key=lambda i:rows[i][k],default=-1)
            for k in ('j','tv','wj','unweighted','ht','sym','cover','omit','h15')}


def generate():
    seen = set()
    for split in SPLITS:
        slots = read('arbitration/'+split+'_slots.gz')
        pred = read('arbitration/'+split+'_pred.gz')
        atoms = read('open_vote/'+split+'.gz')
        repos = {x['repo'].lower() for x in pred.values()}
        assert not (seen & repos)
        seen.update(repos)
        print(split,len(repos),len(slots),Counter(x['lang'] for x in pred.values()),flush=True)
        for task in sorted(slots):
            meta = pred[task]
            row = slots[task]
            sets = [set(x) if ok else None for ok,x in zip(row['valid'],atoms[task])]
            prices = row['usd'] if split=='paid' else None
            cost = (np.mean([v['usd'] for t,v in slots.items() if pred[t]['fold']!=meta['fold']],
                            axis=0).reshape(8,5).mean(1) if prices else range(8))
            def record(plan, pool, choices, used, refs):
                out = {k:int(row['y'][v]) if v>=0 else 0 for k,v in choices.items()}
                expense = {}
                if prices:
                    base = sum(prices[i] for i in pool)
                    expense = {k:round(base+sum(prices[i] for i in refs[:q]),10) for k,q in used.items()}
                return [split,task,meta['repo'].lower(),plan,pool,refs,choices,out,used,expense]

            for s in range(8):
                pool = list(range(s*5,s*5+5))
                other = sorted((j for j in range(8) if j!=s), key=lambda j:cost[j])
                for r in range(5):
                    refs = [5*j+r for j in other]
                    choices, used = fixed(sets, pool, refs)
                    yield record('fixed',pool,choices,used,refs)
            h = meta['history']
            order = sorted(range(8),key=lambda j:-h[j])
            for plan in ('repeat','eight_plain','five_plain','eight_prior','five_prior','three_prior','221_prior'):
                for r in range(5):
                    pool = slate(order, r, plan)
                    yield record(plan,pool,opened(sets,pool,h,plan.endswith('_prior')),{'full':len(pool)},[])


if __name__ == '__main__':
    save('decisions.jsonl.gz', generate())
