"""One selector. No labels or future slots in decide()."""
from math import prod, sqrt, inf

def order(xs, kernel='ptv', mode='aligned'):
    ids = [j for j,x in enumerate(xs) if x is not None]
    rank, bounds = [], {}
    for i in ids:
        x = xs[i]
        ys = [xs[j] for j in ids if j != i]
        h = [len(x & y) for y in ys]
        if kernel == 'ptv':
            votes = [z / max(1,len(y)+.3*(len(x)-z)) for y,z in zip(ys,h)]
        elif kernel == 'ao':
            votes = [z/len(y)*(z/len(x))**.3 if z else 0 for y,z in zip(ys,h)]
        else:
            raise ValueError(kernel)
        score = sum(votes)/max(1,len(ys))
        rank.append((-round(score,12),i))
        cov = len(x & set().union(*ys))/max(1,len(x))
        agreement = 1-prod(1-v for v in votes)
        if mode == 'aligned':
            u = (.40*score+.35*agreement+.25*cov)*sqrt(len(ys)/len(ids))
        elif mode == 'review1':
            recall = sum(z/max(1,len(y)) for y,z in zip(ys,h))/max(1,len(ys))
            u = .55*agreement+.45*recall*cov**.3
        elif mode == 'legacy':
            u = .55*(1-prod(1-2*z/max(1,len(x)+len(y)) for y,z in zip(ys,h)))+.45*cov
        else:
            raise ValueError(mode)
        bounds[i] = min(1.,u)
    return [i for _,i in sorted(rank)],bounds

def frontier(state, cut, known):
    """Return the unknown prefix that is necessary in the worst case."""
    rank,u=state
    active=[];last=0;failed=0
    for i in rank:
        a=known.get(i)
        if a is None:active.append(i)
        if a in (None,1) and u[i]/(1+.5*failed)>cut:
            last=len(active)
        if a==1:break
        failed+=int(a==-1)
    return active[:last]

def scan(state, read, cut=None, known=None):
    """With cut=None return a tiered winner. Otherwise return a trigger or -1."""
    ranked,u = state
    if known is not None and cut is not None:
        # Only unknown grades can increase the number of new queries.
        # Stop even before a cached pass if its confidence is already too low.
        viable=frontier(state,cut,known)
        allowed=set(viable)
        def guarded_read(j):
            if j not in known and j not in allowed:
                return 0
            return read(j)
        return scan(state,guarded_read,cut)
    suffix = [0.]*(len(ranked)+1)
    for pos in reversed(range(len(ranked))):
        suffix[pos] = max(suffix[pos+1],u[ranked[pos]])
    best,grade,failed = -1,-2,0
    for p,i in enumerate(ranked):
        if cut is not None and suffix[p]/(1+.5*failed) <= cut:
            return -1,0.
        a = read(i)
        if a not in (-1,0,1):
            raise ValueError(a)
        if a == 1:
            c = u[i]/(1+.5*failed)
            return (i,c) if cut is None or c>cut else (-1,0.)
        failed += int(a == -1)
        if a>grade:
            best,grade = i,a
    return (best if cut is None else -1),0.

def decide(generate, check, cut, schedule=(2,4,8), kernel='ptv', mode='aligned',
           prune=True, prepared=None):
    """Callbacks take a slot number. Use prepared prefix statistics only for replay."""
    if not schedule or any(a>=b for a,b in zip((0,)+tuple(schedule),schedule)) or not cut>=0:
        raise ValueError('invalid schedule or threshold')
    xs,cache = [],{}
    def read(i):
        if i not in cache:
            cache[i]=check(i)
        return cache[i]
    for k in schedule:
        xs.extend(generate(i) for i in range(len(xs),k))
        state = order(xs,kernel,mode) if prepared is None else prepared[k]
        final = k==schedule[-1]
        j,c = scan(state,read,cut if prune and not final else None,cache)
        if final or (j>=0 and (prune or c>cut)):
            return j,k,tuple(cache)
