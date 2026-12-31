"""Lazy verification on supplied edit sets. No outcome fields or network dependency."""
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'asymmetric'))
from power import select
from pick import ranks


def level(visible):
    fix,regression=visible
    if fix not in (-1,0,1) or regression not in (-1,0,1):
        raise ValueError('Pass +1, missing 0, explicit failure -1')
    return -1 if min(visible)<0 else 2*fix+regression


def rank(pool):
    """Leave each submission out of its own bank. Stable ties in delivery order."""
    freq=Counter(e for a in pool if a is not None for e in a)
    mass=sum(c*c for c in freq.values())
    def score(i):
        a=pool[i]
        hits=sum((freq[e]-1)**2 for e in a)
        other=mass-sum(2*freq[e]-1 for e in a)
        return round(hits/max(1,other),12)
    return sorted([i for i,a in enumerate(pool) if a is not None],key=score,reverse=True)


def verify(pool,provider,available=None):
    """Return original slot and query trace. Provider(i) -> (repair, regression).
    available, when known before running anything, is a common pair of booleans.
    With no availability information reproduce the frozen policy.
    """
    order=rank(pool)
    if not order:return -1,[]
    if available is not None and len(order)==1:return order[0],[]
    upper=3 if available is None else 2*int(available[0])+int(available[1])
    seen={}
    for i in order:
        seen[i]=level(provider(i))
        if seen[i]>upper:raise ValueError('Incorrect predeclared availability')
        if seen[i]==upper:break
    return max(seen,key=seen.get),list(seen)


def reinvest(pool,ballots,provider):
    """Fixed eligible candidates. Charge one query for each displaced ballot at most."""
    ids=[i for i,x in enumerate(pool) if x is not None]
    if not ids:return -1,0,[]
    valid=[pool[i] for i in ids]
    counts=Counter()
    def buy(call):
        x=call()
        if x is not None:counts.update(x)
        return x
    win,n=select(valid,[lambda f=f:buy(f) for f in ballots])
    tie=ranks(valid)
    order=sorted(range(len(valid)),key=lambda i:(sum(counts[e]**2 for e in valid[i]),tie[i]),reverse=True)
    assert win==order[0]
    seen=[]
    for j in order:
        i=ids[j]
        if len(seen)==len(ballots)-n:return i,n,seen
        seen.append(i)
        if level(provider(i))>=0:return i,n,seen
    return ids[win],n,seen
