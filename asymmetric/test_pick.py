"""Independent oracle over concrete suffix sets plus unbounded fresh atoms."""
from itertools import product
from pick import F, BETA, gain, pair, pick, possible


def verify():
    sets = [frozenset(i for i in range(3) if mask >> i & 1) for mask in range(8)]
    checked = pairs = 0
    for a,b in product(sets, repeat=2):
        na, nb, m = len(a), len(b), len(a&b)
        for beta in [F(0), F(1,10), BETA, F(1,2), F(1)]:
            assert gain(na,nb,m,beta) == max(pair(b,x,beta)-pair(a,x,beta) for x in sets)
            pairs += 1
            for prefix in [()] + [(x,) for x in sets] + [(a,b),(a,a),(b,b)]:
                def stats(votes):
                    return (sum(len(x&a) for x in votes),sum(len(x&b) for x in votes),
                            sum(map(len,votes)),len(votes))
                ia,ib,mass,k = stats(prefix)
                for r in range(3):
                    best = -1
                    for suffix in product([None]+sets, repeat=r):
                        votes = tuple(x for x in suffix if x is not None)
                        u,v,z,n = stats(prefix+votes)
                        # Add arbitrarily many outside atoms to any valid suffix
                        # vote iff the cross-product difference grows with mass.
                        if votes and v > u:
                            best = 1
                            break
                        sa = F(u,z+beta*(n*na-u)) if u else 0
                        sb = F(v,z+beta*(n*nb-v)) if v else 0
                        best = max(best, int(sb>sa)-int(sb<sa))
                    for tie in (False,True):
                        actual = possible(na,nb,m,ia,ib,mass,k,r,tie,beta)
                        assert actual == (best>0 or best==0 and tie), (a,b,prefix,r,tie,beta)
                        checked += 1
    # Wider alphabets exercise the nonintegral stationary point.
    for na,nb in product(range(25),repeat=2):
        for m in range(min(na,nb)+1):
            a,b = set(range(na)), set(range(m)) | set(range(na,na+nb-m))
            for beta in [F(1,10),BETA,F(9,10)]:
                xs = [(b-a)|set(range(i)) for i in range(m+1)]
                assert gain(na,nb,m,beta) == max(pair(b,x,beta)-pair(a,x,beta) for x in xs)
                pairs += 1
    assert not possible(1,10,1,1,2,2,1,0,False)
    assert gain(19,13,12) - (1-F(120,151)) > F(1,20)
    for mode in ['pair','micro']:
        assert pick([{'b'},{'a'}],[lambda:{'a'},lambda:{'b'}],mode)==(0,2)
        def forbidden():
            raise AssertionError('Unneeded vote was purchased')
        assert pick([{'a'},{'a'}],[forbidden],mode)==(0,0)
    from choose import choose
    x = 'diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-old\n+new\n'
    y = x.replace('new','other')
    for mode in ('omit','ht','tv','j','cover'):
        assert choose(['',x,x],[forbidden],mode)==(1,0)
        assert choose([x,y],[lambda:y],mode)==(1,1)
        assert choose([''],[forbidden],mode)==(-1,0)
    print('Pair checks:',pairs,'micro predicates:',checked)


if __name__ == '__main__':
    verify()
