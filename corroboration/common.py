"""Repeated-measures utilities and independently implemented patch ranks."""
from pathlib import Path
from collections import Counter,defaultdict
from math import sqrt
import gzip,csv,json,hashlib

D=Path(__file__).resolve().parent
ROOT=D.parent
def read(path):
    with gzip.open(ROOT/path) as rows:
        yield from map(json.loads,rows)

def save(path,rows):
    rows=list(rows)
    with (D/path).open('w',newline='',encoding='utf8') as out:
        w=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def paired(rows):
    """Rows of (cluster, mean-scale change) with one row per task."""
    import numpy as np
    ds=defaultdict(list)
    for k,v in rows:ds[k].append(v)
    n=sum(map(len,ds.values()))
    den=np.array([len(ds[i]) for i in sorted(ds)])
    num=np.array([sum(ds[i]) for i in sorted(ds)])
    rng=np.random.default_rng(2401)
    chunks=[]
    for _ in range(40):
        ix=rng.integers(len(ds),size=(250,len(ds)))
        chunks.extend(num[ix].sum(axis=1)/den[ix].sum(axis=1))
    l,r=np.percentile(chunks,[2.5,97.5])
    loo=(sum(num)-num)/(n-den) if len(ds)>1 else [float('nan')]
    return dict(delta=round(100*sum(num)/n,4),low=round(l*100,4),high=round(r*100,4),loo=round(100*min(loo),4))

def metrics(a,others):
    """All methods see the same reference collection, possibly external."""
    n=len(a)
    votes=Counter()
    js=ptv=ao=total=hit=reverse=0
    k=len(others)
    for b in others:
        votes.update(b)
        h=len(a&b)
        m=len(b)
        total+=m
        hit+=h
        if h:
            js+=h/(m+n-h)
            ptv+=h/(m+.3*(n-h))
            ao+=h/m*(h/n)**.3
            reverse+=h/n*(h/m)**.3
    k=max(k,1)
    return dict(first=0,j=js/k,microJ=hit/max(1,total+n*k-hit),
                ht=hit/max(1,total+.3*(n*k-hit)),cover=hit/max(1,total),
                omit=sum(votes[x]**2 for x in a)/max(1,sum(x*x for x in votes.values())),
                ptv=ptv/k,ao=ao/k,reverse=reverse/k)

def scores(pool):
    return {i:metrics(a,[b for j,b in pool.items() if j!=i]) for i,a in pool.items()}

def pick(values,m,tiers=None):
    return max(values,key=lambda i:(tiers[i] if tiers is not None else 0,
                                    round(values[i][m],12)),default=-1)
