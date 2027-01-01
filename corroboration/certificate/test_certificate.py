"""Independent checks: all tiny atom subsets, exact roots, and adversarial ties."""
from decimal import Decimal as D, localcontext
from itertools import product
from pathlib import Path
import random
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from corroboration.certificate import (locations, gain_upper, _interval, _score,
    _SCALE, ao_kernel, select_with_exact_reference_stop as stop)


def check_intervals():
    # Verify the two rational inequalities certifying C <= 1.00054 in PROOF.md.
    # phi(x)^10 = x^3 * (13/10 - x)^10
    a,b,d=768,769,100000
    assert a**3*(13*d-10*a)**10 < 3**10*d**13 < b**3*(13*d-10*b)**10
    h=10**20
    # (1 - a^1.3)/(1 - b)^.3 < 1.00054. Scale terms downward and upward.
    l1=_interval(a,d,d,h)[0]
    l2=_interval(d-b,d,d-b,h)[0]
    assert (h-l1)*100000 < l2*100054
    # Every triple in a 6-atom universe, not just votes contained in B.
    atoms=[{i for i in range(6) if j >> i & 1} for j in range(64)]
    with localcontext() as ctx:
        ctx.prec=60
        cache={}
        def kernel(x,y):
            h,n,r=len(x&y),len(x),len(y)
            if not h:return D(0)
            if (h,n,r) not in cache:
                cache[h,n,r]=D(h)/D(r)*(D(h)/D(n))**D("0.3")
            return cache[h,n,r]
        count=0
        for x in atoms:
            for y in atoms:
                sizes = len(x),len(y),len(x&y)
                oracle=max(kernel(y,r)-kernel(x,r) for r in atoms)
                precise=D(gain_upper(*sizes))/_SCALE
                cheap=D(gain_upper(*sizes,"envelope"))/_SCALE
                assert D("-1e-56") <= precise-oracle <= D("2e-20")
                assert cheap >= oracle-D("1e-56")
                count+=len(atoms)
        print("all tiny triples",count)


def check_locations():
    rng=random.Random(2714)
    count=0
    for p,q in [(1,10),(1,5),(3,10),(1,2),(7,10),(1,1),(3,2),(2,1)]:
        for _ in range(3000):
            m=rng.randrange(150); a=m+rng.randrange(1,200); b=rng.randrange(1,200)
            n=m+b
            def f(u):
                return ((u+b)/n)**(p/q)-u/(u+b)*(u/a)**(p/q)
            test=locations(a,n,m,p,q)
            assert len(test)<=4
            assert abs(max(map(f,test))-max(map(f,range(m+1))))<1e-14
            count+=1
    # Arbitrary precision. Root bracket for m=b=10^30 lies in the open branch.
    b=m=10**30
    pts=locations(m+b,m+b,m)
    assert len(pts)==4
    x,y=pts[1:3]
    assert y==x+1
    def sign(u):
        return u**3*(3*u+13*b)**10-3**10*(u+b)**13
    assert sign(x)<0<=sign(y)
    print("grid comparison",count,"large bracket",x,y)


def check_rounding():
    # Half tick, 1.5 ticks, and a half with common factors in h,n.
    for h,n,r,expected in [(1,1,2*10**10,0),(3,3,2*10**10,2),
                          (7,7,2*10**10,4),(2,2048,5*10**9,0)]:
        lo,hi=_interval(h,n,r,_SCALE)
        assert _score(lo,hi,[(h,n,r)])==expected
    # Exact rational tie not representable by a finite decimal on each term.
    terms=[(1,1,6*10**10)]*3
    lo,hi=_interval(*terms[0],_SCALE)
    assert _score(3*lo,3*hi,terms)==0
    # One early decision can be wrong if +1e-9 is added to a leader's gap.
    def padded(i,n):
        return {i}|set(range(2,n+1))
    a,b={0},{1}
    votes=[a,padded(0,1501),padded(0,1501),padded(1,1500),padded(1,1502),b]
    score=[sum(ao_kernel(x,r) for r in votes[:5]) for x in (a,b)]
    assert score[0]-score[1] < 1 <= score[0]-score[1]+1e-9
    assert round(score[0],10)<round(score[1]+1,10)
    for rule in ["ao","unit","envelope","full"]:
        assert stop([a,b],votes.__getitem__,6,rule=rule)[:2]==(1,6)
    print("adversarial margin",score[0]-score[1],"winner 1 after 6 votes")


def check_stream():
    candidates=[None,set(),{1},{2},{1,2}]
    count=0
    for a,b in product(candidates, repeat=2):
        for tail in product(candidates,repeat=3):
            w=max((i for i,v in enumerate((a,b)) if v is not None),
                  key=lambda i:round(sum(ao_kernel((a,b)[i],r) for r in tail),10),default=-1)
            for rule in ("unit","envelope","ao"):
                j,k,_=stop([a,b],tail.__getitem__,3,rule=rule)
                assert j==w and 0<=k<=3
            count+=1
    def forbidden(i):
        raise AssertionError("zero-vote decision bought a reference")
    for pool,w in [([], -1),([None],-1),([None,{2}],1),([{3},{3}],0)]:
        assert stop(pool,forbidden,3)[:2]==(w,0)
    assert stop([{1},{2}],forbidden,0)[:2]==(0,0)
    print("short streams",count)


if __name__=="__main__":
    check_intervals()
    check_locations()
    check_rounding()
    check_stream()
