"""Exhaust the small ternary decision trees with arbitrary prior observations."""
from itertools import product
import policy
def test():
    n=w=0
    for size in range(1,5):
        rank=list(range(size))
        for values in product((0.,.5,.75,1.),repeat=size):
            state=rank,dict(enumerate(values))
            for prior in product((None,-1,0,1),repeat=size):
                cache={i:t for i,t in enumerate(prior) if t is not None}
                active=policy.frontier(state,.5,cache)
                def check(completion):
                    seen=set()
                    def ask(i):
                        if i not in cache:seen.add(i)
                        return completion[i]
                    idx,c=policy.scan(state,completion.__getitem__)
                    ans=idx if c>.5 else -1
                    assert policy.scan(state,ask,.5,cache)[0]==ans
                    assert seen<=set(active)
                    return ans,len(seen)
                # A single completion for which every live coordinate is pivotal.
                base=[cache.get(i,0) for i in rank]
                for i in reversed(rank):
                    if prior[i]==1:continue
                    if i in active:
                        trial=base.copy();trial[i]=1
                        if check(trial)[0]==i:
                            base=trial
                            break
                # A cached later trigger, if feasible, is the last possible one.
                known_base=[cache.get(i,0) for i in rank]
                if check(known_base)[0]>=0:base=known_base
                ans,paid=check(base)
                assert paid==len(active)
                for i in active:
                    alt=base.copy();alt[i]=1-base[i]
                    assert check(alt)[0]!=ans
                w+=1
                for z in product(*[(v,) if v is not None else (-1,0,1) for v in prior]):
                    check(z);n+=1
    print('cached states',w,'completions',n)
if __name__=='__main__':test()
