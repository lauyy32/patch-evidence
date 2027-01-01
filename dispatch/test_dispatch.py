import itertools as it
from calibrate import *
from lazy import select
from withdraw import residual
def check():
    assert threshold([('r',1,[(.3,1),(.4,0)])],.5)==.4
    assert threshold([('r',1,[(.3,1),(.4,0)])],.49)==math.inf
    n=0
    for length in range(1,5):
        for trace in it.product(list(it.product((0,.2,.4,.6,1),(0,1))),repeat=length):
            for full in [0,1]:
                c=critical(full,trace)
                for k in (0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1):
                    def regret(u):
                        return int(full>next((y for v,y in trace if v>u),full))
                    direct=max(regret(u) for u in [k]+[v for v,y in trace if v>=k])
                    assert int(c>k)==direct
                    n+=1
    print('Envelope checks',n)
    # A coarse grid containing 0.1, 0.9 and infinity misses this entire harmful interval.
    assert critical(1,[(.2,1),(.4,0),(.9,1)])==.4
    for shape in [(2,3),(3,3),(4,3)]:
        r,c=shape
        for b in it.product([0,1],repeat=r*c):
            i=max(range(r),key=lambda k:sum(b[k*c:(k+1)*c]))
            for order in ('sequence','history'):
                j,z=select(r,c,lambda a,q:b[a*c+q],order)
                assert i==j and len(set(z))==len(z)
    xs=[{1,2},{1,2},{3},{3},{3},{3},{3},{3}]
    calls=[]
    j,n,q=adaptive(lambda i:xs[i],lambda i:calls.append(i) or 1,.5)
    assert (j,n,q)==(0,2,1) and len(calls)==1
    assert adaptive(lambda i:xs[i],lambda i:1,1)[1]==8
    for a in it.product(range(8),repeat=4):
        x={0,1,2}
        z=[(j%3,{k for k in x if (v>>k)&1}) for j,v in enumerate(a)]
        assert residual(x,z)[2]==min(len(set.union(set(),*(v for s,v in z if s!=u))) for u in range(3))
    from prune import guarded
    xs=[{1},{1,2},None,{2,3},{2},set()]
    for tiers in it.product((-1,0,1),repeat=len(xs)):
        for cut in [0,.4,.65,1]:
            args=(xs.__getitem__,tiers.__getitem__,cut,'ptv',(2,4,6))
            j,n,q=adaptive(*args)
            for forward in (True,False):
                h,k,w=guarded(*args,forward=forward)
                assert (h,k)==(j,n) and (not forward or w<=q)
    print('Lazy choices, strict equality, API and deletion checks passed')
if __name__=='__main__':check()
