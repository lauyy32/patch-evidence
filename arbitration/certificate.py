"""Lazy patch voting with a worst-case stop certificate, no outcome access."""
from fractions import Fraction as F

def sim(a,b):
    return F(len(a&b),max(1,len(a|b)))

def matrix(candidates):
    return [[sim(a,b) if i!=j else F(0) for j,b in enumerate(candidates)] for i,a in enumerate(candidates)]

def bound(candidates,g,i,j,rule):
    if candidates[i]==candidates[j] or not candidates[j]:
        return 0
    return 1-g[i][j] if rule=='metric' else 1

def locked(candidates,g,total,rank,left,rule='metric'):
    """Can any suffix of at most left valid voters dislodge the leader?
    Ties use the fixed rank, higher wins. Decimal rounding needs a conservative guard.
    """
    i=max(range(len(total)),key=lambda a:(total[a],rank[a]))
    for j in range(len(total)):
        if j==i:
            continue
        change=left*bound(candidates,g,i,j,rule)
        gap=total[i]-total[j]-change
        if gap<0 or (gap==0 and rank[i]<rank[j]):
            return None
    return i

def elect(candidates,callbacks,rule='metric',decimals=None):
    """callbacks are zero-argument functions, returning edit sets or None.
    External consensus, internal similarity for ties. Never instantiate a skipped voter.
    """
    if not candidates:
        raise ValueError('No eligible candidate')
    g=matrix(candidates)
    rank=[(round(float(sum(row)/max(1,len(row)-1)),7),-i) for i,row in enumerate(g)]
    total=[F(0)]*len(g)
    n=0
    for q,call in enumerate(callbacks):
        if rule!='full':
            # Round-20 uses seven decimals. Guard by one full rounding bin plus slack.
            i=locked(candidates,g,total,rank,len(callbacks)-q,rule)
            if i is not None:
                if decimals is None or all(rank[i]>rank[j] or
                    total[i]-total[j]-(len(callbacks)-q)*bound(candidates,g,i,j,rule)>
                    F(2*len(callbacks),10**decimals) for j in range(len(g)) if j!=i):
                    return i,q
        voter=call()
        if voter is not None:
            total=[s+sim(c,voter) for s,c in zip(total,candidates)]
            n+=1
    def score(j):
        s=total[j]/max(1,n)
        return (round(float(s),decimals) if decimals is not None else s,rank[j])
    return max(range(len(total)),key=score),len(callbacks)

def last(prefix,old_strength,new_strength,rule='metric'):
    """Return the safe prefix winner, or None to request the final candidate.
    Exact for strongest-source-first, ties by within-slate average including all votes.
    """
    if not prefix or new_strength>=old_strength:
        return None
    g=matrix(prefix)
    return locked(prefix,g,[sum(r) for r in g],[-i for i in range(len(g))],1,rule)
