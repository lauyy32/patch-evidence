"""Exact stopping for squared support (Round 20 omission) and nested controls."""
from collections import Counter
from pick import ranks


def limit(a,b,counts,seen,r,rule):
    # Current squared scores are already included in the leader margin.
    extra = b-a
    n = len(extra)
    if rule == 'separate':
        # B gets all its possible gains, A receives none.
        return sum(2*r*counts[e]+r*r for e in b) if extra else 0
    if rule == 'size':
        return n*r*(2*len(seen)+r)
    if rule == 'pairwise':
        total = sum(min(n,len(b & x),len(x-a)) for x in seen)
    elif rule == 'exact':
        total = sum(counts[e] for e in extra)
    else:
        raise ValueError(rule)
    return r*(2*total+r*n)


def select(pool,calls,rule='exact'):
    if not pool:
        return -1,0
    rank = ranks(pool)
    counts = Counter()
    seen = []
    ids = range(len(pool))
    for pos in range(len(calls)+1):
        scores = [sum(counts[e]**2 for e in a) for a in pool]
        i = max(ids,key=lambda j:(scores[j],rank[j]))
        r = len(calls)-pos
        if not r or all((scores[j]+limit(pool[i],pool[j],counts,seen,r,rule),rank[j])
                        < (scores[i],rank[i]) for j in ids if j!=i):
            return i,pos
        x = calls[pos]()
        if x is not None:
            counts.update(x)
            seen.append(x)
