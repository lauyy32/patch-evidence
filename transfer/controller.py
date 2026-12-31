"""Pure-Python deployable rules. No labels, outcome logs or service credentials."""
from collections import defaultdict
from math import floor

def pair(x,y):
    hit=len(x&y)
    return hit/max(1,hit+len(y-x)+.3*len(x-y))

def order(pool):
    valid=[i for i,v in enumerate(pool) if v is not None]
    def score(i):
        return round(sum(pair(pool[i],pool[j]) for j in valid if j!=i)/max(1,len(valid)-1),12)
    return sorted(valid,key=score,reverse=True)

def select(pool,check=None,cache=None):
    """Stable exact winner under pass > unknown > failure. None is an invalid submission."""
    answers={} if cache is None else cache
    ranked=order(pool)
    if check is None:return ranked[0] if ranked else -1
    for i in ranked:
        if i not in answers:answers[i]=check(i)
        if answers[i] not in (-1,0,1):raise ValueError('expected +1, 0, -1')
        if answers[i]==1:return i
    return max(ranked,key=answers.get,default=-1)

def adaptive(generate,check,maximum=8):
    """generate(i) -> set or None, check(i) -> tier. Budget tradeoff, not winner preservation."""
    if maximum<1:raise ValueError('empty budget')
    cache={}
    pool=[generate(i) for i in range(min(maximum,4))]
    win=select(pool,check,cache)
    if win>=0 and cache[win]==1 and pool[win]:
        other={a for j,x in enumerate(pool) if x is not None and j!=win for a in x}
        if 2*len(pool[win]&other)>=len(pool[win]):return win,len(pool),cache
    pool.extend(generate(i) for i in range(len(pool),maximum))
    return select(pool,check,cache),len(pool),cache

def triage(rows,pct=20,extra_screen=False):
    """One project. Rows (issue, id, agent, atoms, eligible), including ineligible references.
    Returns identifiers to review. No automated deployment or approval.
    Basic queue uses PTV. Extra-screen queue uses agent count then other-agent support.
    """
    if not 0<=pct<=100:raise ValueError('invalid percentage')
    groups=defaultdict(list)
    for task,key,agent,x,eligible in rows:groups[task].append((key,agent,x,eligible))
    queue=[]
    for g in groups.values():
        n=len({a for _,a,_,ok in g if ok})
        for k,a,x,ok in g:
            if not ok:continue
            if extra_screen:
                bank=[y for _,b,y,_ in g if b!=a and y]
                hits=sum(len(x&y) for y in bank)
                value=(n,hits/max(1,sum(map(len,bank))+.3*(len(x)*len(bank)-hits)))
            else:
                value=sum(pair(x,y) for key,_,y,eligible in g if eligible and key!=k)/max(1,sum(q[3] for q in g)-1)
            queue.append((value,k))
    return [k for _,k in sorted(queue)[:floor(len(queue)*pct/100)]]
