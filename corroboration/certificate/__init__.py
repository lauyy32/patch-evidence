"""Certified, demand-driven reference generation for a fixed slate of edits.

Scores are AO(gamma=3/10), summed in the reals and rounded once, half-even,
to ten decimals. Ties prefer the earlier original slot. See PROOF.md.
The kernel is also exported for ordinary, non-certificate scoring.
"""
from functools import lru_cache


def ao_kernel(A, B):
    if not A or not B:
        return 0.0
    h = len(A & B)
    return (h / len(B)) * (h / len(A)) ** 0.3


def locations(na, nb, m, p=3, q=10):
    """Integer candidates for the single-vote maximum, gamma=p/q > 0."""
    if not (0 <= m <= min(na, nb) and p > 0 and q > 0):
        raise ValueError("invalid set sizes or exponent")
    b = nb - m
    if not b or not m:
        return (m,)
    # On the rising branch of phi, find the first integer with f' <= 0.
    # If none exists, bracket the right edge of that branch.
    end = m if p >= q else min(m, p * b // (q - p))
    lo, hi = 0, end + 1
    rhs = p**q * na**p
    lhs = nb**p
    while hi - lo > 1:
        u = (lo + hi) // 2
        if u**p * (p*u + (p+q)*b)**q * lhs >= rhs * (u+b)**(p+q):
            hi = u
        else:
            lo = u
    return tuple(sorted({0, m, lo, min(hi, m)}))


def _tenth_root(n):
    """floor(n**(1/10)), by integer Newton iteration from an upper bound."""
    if not n:
        return 0
    x = 1 << ((n.bit_length()+9)//10)
    while True:
        y = (9*x + n//x**9)//10
        if y >= x:
            return x
        x = y


@lru_cache(maxsize=65536)
def _interval(h, n, r, scale):
    """Outward integer bounds on scale*K when |A|=n, |R|=r, |A & R|=h."""
    if not h:
        return (0, 0)
    num = h**13 * scale**10
    den = n**3 * r**10
    a = _tenth_root(num // den)
    return a, a + int(a**10 * den != num)


_SCALE = 10**20
_TICKS = 10**10


@lru_cache(maxsize=65536)
def gain_upper(na, nb, m, rule="ao"):
    """An outward bound on the single-vote real gain, in units of 10^-20."""
    if not 0 <= m <= min(na, nb):
        raise ValueError("invalid intersection")
    if not nb or na == nb == m:
        return 0
    if not m or rule == "unit":
        return _SCALE
    b = nb - m
    if rule == "envelope":
        # Size-and-overlap envelope, proved in PROOF.md. No root search in u.
        n = max(na, nb)
        penalty = _SCALE - _interval(nb, n, nb, _SCALE)[0]
        u = _interval(b, n, b, _SCALE)[1]
        return min(_SCALE, penalty + (100054*u + 99999)//100000)
    if rule != "ao":
        raise ValueError("unrecognized bound")
    return max(_interval(u+b, nb, u+b, _SCALE)[1] -
               _interval(u, na, u+b, _SCALE)[0] for u in locations(na, nb, m))


def _rounded(n, scale):
    d = scale // _TICKS
    a, b = divmod(n, d)
    return a + int(2*b > d or (2*b == d and a % 2))


def _score(lo, hi, terms):
    """Exact half-even rounding of a sum of nonnegative tenth roots."""
    scale = _SCALE
    while _rounded(lo, scale) != _rounded(hi, scale):
        # A rational halfway sum requires every contributing root rational.
        from fractions import Fraction
        rational = Fraction(0)
        for h,n,r in terms:
            z = Fraction(h**13, r**10 * n**3)
            a, d = _tenth_root(z.numerator), _tenth_root(z.denominator)
            if a**10 != z.numerator or d**10 != z.denominator:
                break
            rational += Fraction(a,d)
        else:
            return round(rational * _TICKS)
        scale *= scale
        vals = [_interval(*term, scale) for term in terms]
        lo, hi = map(sum, zip(*vals))
    return _rounded(lo, scale)


def select_with_exact_reference_stop(candidates, ref_generator, n_refs, *, rule="ao"):
    """Buy only a certified prefix. Each ref_generator(k) returns a set or None.

    Returns (original candidate slot, calls made, prefix scores). Scores are
    rounded to ten decimals, not guaranteed to equal full-stream scores.
    No candidate eligible -> (-1,0,{}). Use rule='full' to disable stopping.
    """
    if not isinstance(n_refs, int) or n_refs < 0 or rule not in ("ao","unit","envelope","full"):
        raise ValueError("invalid budget or rule")
    pool = {i:frozenset(x) for i,x in enumerate(candidates) if x is not None}
    if not pool:
        return -1, 0, {}
    terms = {i:[] for i in pool}
    lo = dict.fromkeys(pool, 0)
    hi = lo.copy()
    for k in range(n_refs + 1):
        scores = {i:_score(lo[i], hi[i], terms[i]) for i in pool}
        a = max(scores, key=scores.get)
        left = n_refs - k

        def cannot_pass(j):
            if pool[a] == pool[j]:
                return a < j
            bound = gain_upper(len(pool[a]),len(pool[j]),len(pool[a]&pool[j]),rule)
            gap = lo[a] - hi[j] - left * bound
            return gap >= 0 if a < j else gap > _SCALE // _TICKS

        if not left or (rule != "full" and all(cannot_pass(j) for j in pool if j != a)):
            return a, k, {i: v/_TICKS for i,v in scores.items()}
        x = ref_generator(k)
        if x:
            for i,y in pool.items():
                h = len(x & y)
                if h:
                    term = h, len(y), len(x)
                    terms[i].append(term)
                    l,u = _interval(*term, _SCALE)
                    lo[i] += l
                    hi[i] += u
