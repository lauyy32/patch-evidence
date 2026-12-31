"""Exact identity-preserving stopping for an expanding pool. No outcomes or prices."""
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from math import comb
import numpy as np

def jaccard(a,b):
    return F(len(a&b),max(1,len(a|b)))

def triangle(old,leader,left):
    """Upper bound on new candidate support, minus (left-1)*J(x,leader).
    Disjoint pairs and triples, plus cancellation with copies of the negative term.
    """
    @lru_cache(None)
    def edge(i,j):
        return jaccard(old[i],old[j])
    @lru_cache(None)
    def solve(ids,q):
        if not ids:return F(0)
        i,*rest=ids
        ans=int(bool(old[i]))+solve(tuple(rest),q)
        if q:
            ans=min(ans,1-jaccard(old[i],leader)+solve(tuple(rest),q-1))
        for r,j in enumerate(rest):
            other=rest[:r]+rest[r+1:]
            ans=min(ans,1+edge(i,j)+solve(tuple(other),q))
            for k in rest[r+1:]:
                ans=min(ans,(3+edge(i,j)+edge(i,k)+edge(j,k))/2+
                        solve(tuple(t for t in other if t!=k),q))
        return ans
    return solve(tuple(range(len(old))),left-1)

def envelope(old,leader,left):
    """Cardinality-wise upper envelope. Only upward-rounded nonnegative benefits.
    Unseen atoms with weight 0 may always be added. Integer arithmetic to avoid false locks.
    """
    n=[len(s) for s in old]
    total=sum(n)
    if not total:return F(0)
    scale=10**9
    limit=min(4096,2*total)
    if len(n)>30 or total+len(leader)>10**8:
        return F(len(n))
    masks=Counter(tuple(int(t in s) for s in [*old,leader]) for t in set().union(*old))
    types=np.asarray(list(masks),dtype=np.int64)
    count=np.asarray(list(masks.values()),dtype=np.int64)
    # Tail: every positive intersection is at most |B|, every union at least k.
    bound=F(total,limit+1)
    for start in range(1,limit+1,256):
        k=np.arange(start,min(limit+1,start+256),dtype=np.int64)[:,None]
        divisor=np.maximum(k,np.array(n,dtype=np.int64))
        gains=(scale+divisor-1)//divisor
        penalty=((left-1)*scale)//np.maximum(1,k+len(leader)-1)
        weights=np.maximum(0,np.column_stack([gains,-penalty])@types.T)
        order=np.argsort(-weights,axis=1)
        size=count[order]
        amount=np.clip(k-(size.cumsum(1)-size),0,size)
        upper=(amount*np.take_along_axis(weights,order,axis=1)).sum(1).max()
        bound=max(bound,F(int(upper),scale))
    return bound

def state(rows,prior):
    ids=[i for i,s in enumerate(rows) if s is not None]
    scores={i:prior[i]+sum(jaccard(rows[i],rows[j]) for j in ids if j!=i) for i in ids}
    return (max(ids,key=scores.get) if ids else -1),scores

def proof(rows,prior,mode='atoms'):
    """Return the winning slot if certified. None requests another generation."""
    r=len(prior)-len(rows)
    assert r>=0
    a,s=state(rows,prior)
    if not r:return a
    if a<0:return None
    leader=rows[a]
    for b in s:
        if b==a:continue
        change=0 if not rows[b] or leader==rows[b] else (
            1 if mode=='unit' else 1-jaccard(leader,rows[b]))
        gap=s[a]-s[b]-r*change
        if gap<0 or (not gap and b<a):return None
    # A copy of a valid nonempty leader can win on a higher source prior.
    best=max(prior[len(rows):])
    if best>prior[a] and leader:return None
    old=[rows[j] for j in s if j!=a]
    target=s[a]-best-(r-1)
    if target<0:return None
    if len(old)<=target:return a
    if mode=='unit':return None
    if triangle(old,leader,r)<=target:return a
    if mode=='atoms' and envelope(old,leader,r)<=target:return a
    return None

def choose(callbacks,history=None,mode='atoms'):
    """Providers return edit sets or None for invalid slots. Output index, calls."""
    n=len(callbacks)
    if not 1<=n<=10:raise ValueError('Use 1 to 10 scheduled calls')
    if mode not in ('atoms','triangle','unit','full'):raise ValueError(mode)
    if history is None:history=[0]*n
    if len(history)!=n:raise ValueError('Need one frozen prior per slot')
    prior=[(n-1)*F(str(p)) for p in history]
    seen=[]
    for i,call in enumerate(callbacks):
        a=proof(seen,prior,mode) if mode!='full' else None
        if a is not None:return a,i
        seen.append(call())
    return state(seen,prior)[0],n

def categories(rows,rule):
    """Unit vote per valid submission, category = identical edit set, earliest first."""
    counts=Counter()
    ids={}
    for i,x in enumerate(rows):
        if x is not None:
            counts[x]+=1
            ids.setdefault(x,i)
        if not counts:continue
        a=counts.most_common(1)[0][0]
        r=len(rows)-i-1
        if rule=='plurality':
            if counts[a]>=r and all(counts[a]>=counts[b]+r+(ids[b]<ids[a])
                                    for b in counts if b!=a):return ids[a],i+1
        elif rule=='beta':
            first=counts[a]
            second=max([counts[b] for b in counts if b!=a]+[0])
            n=first+second+1
            if 20*sum(comb(n,j) for j in range(first+1))>19*(2**n):return ids[a],i+1
    return (ids[counts.most_common(1)[0][0]] if counts else -1),len(rows)
