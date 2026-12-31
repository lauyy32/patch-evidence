"""Exploratory strengthening. No dependence on grades, prices or ungenerated calls."""
from collections import Counter
from functools import lru_cache
from itertools import combinations
from lock import F,jaccard,state,proof,envelope

def cover(old,a,q):
    # Optimize the triangle bound over cycle covers, including negative-term copies.
    from scipy.optimize import linear_sum_assignment
    s=old+[a]*q
    n=len(old)
    if not s:return F(0)
    def cap(i,j):
        if i>=n and j>=n:return F(2)
        if j>=n or i>=n:
            return 2-jaccard(s[i],s[j])
        return 1+jaccard(s[i],s[j]) if s[i] and s[j] else F(int(bool(s[i]))+int(bool(s[j])))
    m=[[cap(i,j) for j in range(len(s))] for i in range(len(s))]
    # Even a suboptimal permutation supplies a valid bound. Sum exactly.
    _,perm=linear_sum_assignment([[float(v) for v in r] for r in m])
    return sum(m[i][j] for i,j in enumerate(perm))/2-q

def median_bound(old,threshold,limit=1200):
    """Return an upper bound on sum J(X,B) with no negative terms.
    Branch on membership classes after the endpoint and dominance reductions.
    A budget overrun always means conservative fallback.
    """
    sets=[s for s in old if s]
    n=len(sets)
    if not n:return F(0)
    union=set().union(*sets)
    groups=Counter(sum((1<<i) for i,s in enumerate(sets) if x in s) for x in union)
    size=[len(s) for s in sets]
    best=max(sum(jaccard(s,t) for t in sets) for s in sets)
    if best>threshold:return F(n)
    # Best may be an upper bound already if one set coincides with the union.
    nodes=0
    def visit(pending,inter,possible,used):
        nonlocal nodes,best
        nodes+=1
        if nodes>limit:return False
        # Maximize each individual term independently over the partial box.
        ub=sum(F(possible[i],size[i]+used-inter[i]) for i in range(n))
        if ub<=max(best,threshold):return True
        if not pending:
            best=max(best,ub)
            return best<=threshold
        select=max(pending,key=lambda m:(bin(m).count("1"),groups[m],m))
        weight=groups[select]
        hit=[inter[i]+weight*((select>>i)&1) for i in range(n)]
        if not visit(pending-{select},hit,possible,used+weight):return False
        # Excluding a class excludes every subset of it in a maximizing endpoint.
        dropped={m for m in pending if m&select==m}
        remaining=[possible[i]-sum(groups[m] for m in dropped if (m>>i)&1) for i in range(n)]
        return visit(pending-dropped,inter,remaining,used)
    if visit(set(groups),[0]*n,size,0):
        return min(F(n),threshold)
    return F(n)

def tests(rows,priors):
    # Maximal tightness diagnostics. Disjoint or repeated witnessed alternatives.
    t=len(rows)
    r=len(priors)-t
    a,s=state(rows,priors)
    if not r:return 'full'
    if a<0:return 'empty'
    A=rows[a]
    old=[rows[b] for b in s if b!=a]
    for b in s:
        if b==a:continue
        z=0 if not rows[b] or A==rows[b] else 1-jaccard(A,rows[b])
        if s[a]-s[b]<r*z or (s[a]-s[b]==r*z and b<a):return 'prior_rival'
    h=max(priors[t:])
    q=r-1
    target=s[a]-h-q
    if target<0 or (h>priors[a] and A):return 'new_rival'
    if len(old)<=target:return 'unit_new'
    if cover(old,A,q)<=target:return 'cover'
    # A witness outside the union is always admissible. Try known shapes and their union too.
    for x in old+[set().union(*old)]:
        if x and sum(jaccard(x,b) for b in old)-q*jaccard(x,A)>target:return 'new_rival'
    if envelope(old,A,r)<=target:return 'atoms'
    # Pair up to q closest terms with negative copies. Remaining negative terms <= 0.
    order=sorted(old,key=lambda b:-jaccard(b,A))
    tax=F(0)
    for j in range(min(q,len(order))+1):
        if j:tax+=1-jaccard(order[j-1],A)
        if tax<=target and median_bound(order[j:],target-tax)<=target-tax:return 'classes'
    return 'unresolved'

def advanced(callbacks,history=None,mode='classes'):
    """Apply to a lazy provider schedule. Never round a certification comparison."""
    from lock import state
    if not 1<=len(callbacks)<=10:raise ValueError('1..10 slots')
    if history is None:history=[0]*len(callbacks)
    if len(history)!=len(callbacks):raise ValueError('schedule size')
    if mode not in ('cover','atoms','classes'):raise ValueError(mode)
    levels=['unit_new','cover','atoms','classes']
    allowed=levels[:levels.index(mode)+1]
    priors=[F(str(p))*(len(callbacks)-1) for p in history]
    rows=[]
    for i,f in enumerate(callbacks):
        if tests(rows,priors) in allowed:return state(rows,priors)[0],i
        rows.append(f())
    return state(rows,priors)[0],len(rows)
