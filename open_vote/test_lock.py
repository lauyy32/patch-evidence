from itertools import product,combinations_with_replacement
import unittest
from lock import *
from refine import advanced,tests,median_bound,cover
from pick import select

U=[frozenset(i for i in range(3) if mask&(1<<i)) for mask in range(8)]
class Certificate(unittest.TestCase):
    def test_all_continuations(self):
        small=U[:4]+[None]
        total=0
        for h in ([0]*4,[F(3,4),F(1,2),F(1,4),F(1,3)]):
            p=[3*x for x in h]
            for m in range(1,4):
                for rows in product(small,repeat=m):
                    stop=tests(rows,p)
                    cert=proof(rows,p)
                    if stop in ('unit_new','cover','atoms','classes') or cert is not None:
                        w=state(rows,p)[0]
                        for tail in product(small,repeat=4-m):
                            self.assertEqual(state(rows+tail,p)[0],w)
                            total+=1
        self.assertGreater(total,0)
    def test_upper_bounds(self):
        for old in combinations_with_replacement(U,3):
            real=max(sum(jaccard(x,b) for b in old) for x in U)
            self.assertGreaterEqual(median_bound(list(old),real),real)
            if real:
                self.assertGreater(median_bound(list(old),real-F(1,100)),real-F(1,100))
            for a in U[::3]:
                q=1
                actual=max(sum(jaccard(x,b) for b in old)-q*jaccard(x,a) for x in U)
                self.assertGreaterEqual(envelope(list(old),a,q+1),actual)
                self.assertGreaterEqual(cover(list(old),a,q),actual)
    def test_new_winner(self):
        # Every old candidate ties. The last patch combines two disjoint edits.
        v=[frozenset([0]),frozenset([1]),frozenset([0,1])]
        self.assertEqual(advanced([lambda x=x:x for x in v]),(2,3))
    def test_candidates_are_also_votes(self):
        for old in combinations_with_replacement(U,3):
            a=state(old,[0]*3)[0]
            for x in U:
                final=old+(x,x)
                _,scores=state(final,[0]*5)
                predicted=sum(jaccard(x,j)-jaccard(old[a],j) for i,j in enumerate(old) if i!=a)+jaccard(x,x)-jaccard(x,old[a])
                self.assertEqual(scores[3]-scores[a],predicted)
    def test_provider_skipped(self):
        text='--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-a\n+b'
        def reject():raise AssertionError("unneeded call")
        result=select([lambda:text]*3+[reject]*2)
        self.assertEqual((result['position'],result['calls']),(0,3))
    def test_failed_slots(self):
        self.assertEqual(select([lambda:None]*5)['position'],-1)
        self.assertEqual(select([lambda:'',lambda:'x'*250001,lambda:'diff'])['position'],2)
    def test_tie_and_empty_projection(self):
        for seq in product([None,U[0],U[1]],repeat=5):
            got=advanced([lambda x=x:x for x in seq])[0]
            self.assertEqual(got,state(seq,[0]*5)[0])

if __name__=='__main__':unittest.main()
