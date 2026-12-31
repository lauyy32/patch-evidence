"""Fixed eligible slate. A callback buys one vote (set) or returns None.
Use Fraction or a decimal string for beta. Larger internal Jaccard wins ties,
then earlier input slot. No labels, prices or future content are needed.
"""
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt, lcm

BETA = F(3, 10)


def pair(a, x, beta=BETA):
    hit = len(a & x)
    return hit / (len(x) + F(beta) * (len(a) - hit)) if hit else F(0)


def ranks(pool):
    return [(sum(pair(a, b, 1) for j, b in enumerate(pool) if i != j), -i)
            for i, a in enumerate(pool)]


@lru_cache(maxsize=65536)
def gain(na, nb, m, beta=BETA):
    """Exact one-vote gain for B against A, including an invalid vote."""
    b = nb - m
    if not nb or na == nb == m:
        return F(0)
    if beta == 1:
        return 1 - F(m, na + b)
    if beta == 0:
        return F(int(b > 0))
    c = 1 - beta
    p, q, d = b + beta*m, b + beta*na, beta*nb
    # Rationalize the derivative root. Floor exactly, including near an integer.
    alpha, offset = (q-p)/(c*(q-d)), q*(d-p)/(c*(q-d))
    scale = lcm(alpha.denominator, offset.denominator)
    rad = int(alpha*scale)**2 * q*d
    u = (int(offset*scale) + isqrt(rad.numerator//rad.denominator)) // scale
    return max((i+b)/(p+c*i) - i/(q+c*i) for i in {0, m, u, u+1} if 0 <= i <= m)


def possible(na, nb, m, ia, ib, mass, k, r, tie_b, beta=BETA):
    """Can B prevail? Arbitrary finite sets, including empty, or invalid.
    Compare using integer cross products. tie_b says B has higher fixed priority.
    """
    b = nb - m
    if r and ia - ib < r*b:
        return True
    p, q = beta.numerator, beta.denominator

    def wins(v, t):
        # Every future valid reference contains B-only and t shared atoms.
        z = v*(b+t)
        common = q*(mass+z)
        w = p*(k+v)
        f = (common+w*na)*(ib+z) - (common+w*nb)*(ia+v*t)
        return f > 0 or (f == 0 and tie_b)

    return wins(0, 0) or (r > 0 and (wins(r, 0) or wins(r, m)))


def pick(pool, calls, mode='micro', beta=BETA):
    """Return (pool index, number bought). Invalid candidates must be removed.
    mode micro, relaxed (ignore shared atoms), pair, unit, full_micro or full_pair.
    """
    beta = F(str(beta))
    if not 0 <= beta <= 1 or mode not in (
            'micro', 'relaxed', 'pair', 'unit', 'full_micro', 'full_pair'):
        raise ValueError((mode, beta))
    if not pool:
        return -1, 0
    rank = ranks(pool)
    n = list(map(len, pool))
    micro = mode in ('micro', 'relaxed', 'full_micro')
    ids = range(len(pool))
    scores = [0]*len(pool)
    k = mass = 0
    for pos in range(len(calls)+1):
        r = len(calls)-pos
        def key(i):
            s = scores[i]
            if micro and s:
                s = F(s, mass + beta*k*n[i])
            return s, rank[i]

        a = max(ids, key=key)
        if not r:
            return a, pos

        def threatens(b):
            m = len(pool[a] & pool[b])
            tie = rank[b] > rank[a]
            if micro:
                return possible(n[a], n[b], 0 if mode == 'relaxed' else m,
                                scores[a], scores[b], mass, k, r, tie, beta)
            g = (int(n[b] > 0 and pool[a] != pool[b]) if mode == 'unit'
                 else gain(n[a], n[b], m, beta))
            diff = scores[b] + r*g - scores[a]
            return diff > 0 or (diff == 0 and tie)

        if not mode.startswith('full') and not any(threatens(b) for b in ids if a != b):
            return a, pos
        x = calls[pos]()
        if x is not None:
            k += 1
            mass += len(x)
            for i in ids:
                scores[i] += len(pool[i] & x) if micro else pair(pool[i], x, beta)
