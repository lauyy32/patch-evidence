"""Construct two continuations of the *same* prefix. One is abstentions only.
This diagnoses the earliest possible safe stop in the unconstrained set model.
"""
from replay import *
from lock import jaccard
from itertools import combinations
from collections import Counter

def challenge(observed,p,limit=20000):
    r=len(p)-len(observed)
    a,s=state(observed,p)
    def beats(x):
        b=state(observed+[x]*r,p)[0]
        return b!=a
    if a<0:
        assert beats(frozenset({-1}))
        return 'empty'
    for b in s:
        if b==a:continue
        if beats(observed[b]):return 'observed'
    if beats(observed[a]):return 'same'
    if beats(frozenset({-1})):return 'disjoint'
    pool=[v for v in observed if v is not None]
    # Try sets built solely from observed support patterns, without revealing the tail.
    u=set().union(*pool)
    for k in range(1,len(pool)+1):
        if beats({x for x in u if sum(x in z for z in pool)>=k}):return 'threshold'
    for b,c in combinations(pool,2):
        if beats(b|c) or beats(b&c):return 'combination'
    for x in sorted(u):
        if beats(set(observed[a])^{x}):return 'single'
    return 'unknown'

def main():
    with gzip.open(ROOT/'prefix.csv.gz','rt') as f:
        rows=list(csv.DictReader(f))
    groups=defaultdict(Counter)
    indices={tag:{args[0]:args for args in inputs(tag)} for tag in ['paid','multi','reserve']}
    for item in rows:
        name=item['score'];plan=item['plan']
        if plan!='repeat' and not (plan=='eight' and name=='prior'):continue
        k,t,h,tag,y,repo=indices[item['group']][item['task']]
        sources=schedule(h)[plan]
        p=[(len(sources)-1)*F(str(h[i] if name=='prior' else 0)) for i in sources]
        j=int(item['rotation'])
        ix=[5*i+(j+sources[:l].count(i))%5 for l,i in enumerate(sources)]
        n=int(item['classes'])
        result=challenge([t[b] for b in ix[:n-1]],p)
        d=groups[tag,plan]
        d[result]+=1
        d['requests']+=1
        d['stopped']+=int(n<len(ix))
        slot=int(item['slot'])
        d['stopped_failures']+=int(n<len(ix) and (slot<0 or not y['y'][slot]))
        if result=='unknown':
            d['further_calls_upper']+=n
            if tag=='paid':d['further_usd_upper']+=sum(y['usd'][b] for b in ix[:n])
    stats=[]
    for (tag,plan),d in groups.items():
        row=dict(group=tag,plan=plan,**{k:d[k] for k in ('requests','stopped','stopped_failures','empty','observed','same','disjoint',
                            'threshold','combination','single','unknown','further_calls_upper','further_usd_upper')})
        if tag!='paid':row['further_usd_upper']=''
        stats.append(row)
    write(ROOT/'ceiling.csv',stats)

if __name__=='__main__':main()
