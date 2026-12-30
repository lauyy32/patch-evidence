"""Synthetic checks. No external packages, project imports, or outcome labels."""
import unittest
from decide import decisions, prepare,extract
from statistics19 import compute
from audit19 import numerically_equal,strict_vote

class Rules(unittest.TestCase):
    def setUp(self):
        self.plan=dict(zero=0,proxy=0,rank=[0,1,2],short=0,sets={'guide':[0,1]})
    def score(self,*ss):
        rows=[[(x,x,0) for x in s] for s in ss]
        return decisions(self.plan,rows)
    def test_support(self):
        self.assertEqual(self.score('FP','PP','PP')['guide'],1)
        self.assertEqual(self.score('FP','PP','PP')['trace_guide'],0)
        self.assertEqual(self.score('FF','PF','FP')['guide'],0)
        self.assertEqual(self.score('?P','PP','PP')['guide'],0)
        self.assertEqual(self.score('FP','P?','PF')['guide'],0)
        self.assertEqual(self.score('F?','PP','PP')['guide'],1)
        self.assertEqual(self.score('PP','FF','FF')['guide'],0)
        rows=[[('F','same',0),('F','same',0)],[('P','same',1),('P','same',1)], [('?','?',0)]*2]
        self.assertEqual(decisions(self.plan,rows)['guide'],0)
        rows[1][0]=('P','other',1)
        self.assertEqual(decisions(self.plan,rows)['trace_guide'],1)
    def test_order_and_unknown_vote(self):
        rows=[[('P','same',0)]*2,[('?','?',0)]*2,[('?','?',0)]*2]
        self.assertEqual(strict_vote(self.plan,rows),0)
        self.assertEqual(decisions(self.plan,rows)['vote_guide'],1)
    def test_direction(self):
        pool=[{'h':'x'},{'h':'y'},{'h':'z'}]
        pilots=[{'h':'a'},{'h':'b'}]
        fs=dict(x={'prior'},y={'prior','context'},z={'alt'},a={'prior'},b={'alt'})
        p=prepare('k','s',pool,pilots,fs,{'a':'PF','b':'FP'},'FF',[1,2])
        self.assertEqual(p['sets']['guide'][0],1)
        self.assertEqual(p['sets']['split'][0],0)
        abstain=prepare('k','s',pool,pilots,fs,{},'PP',[1,2])
        self.assertEqual(abstain['sets']['guide'],[])
        self.assertEqual(decisions(abstain,[[],[],[]])['guide'],0)
    def test_numeric(self):
        self.assertTrue(numerically_equal({'k':[50.0]}, {'k':[50]}))
        self.assertFalse(numerically_equal([True],[1]))
        self.assertFalse(numerically_equal(1,1.00000001))
    def test_group_weighting(self):
        d={k:dict(split='test',repo='r'+str(i//2)) for i,k in enumerate('abc')}
        p={};y={};pp={}
        for i,k in enumerate('abc'):
            p[k]={'target':{}};pp[k]={}
            for s in 'st'[:1+(i==0)]:
                p[k]['target'][s]=[dict(t=k+s+x,h=k+s+x) for x in '01']
                y[k+s+'0']=i==1;y[k+s+'1']=i==0
                pp[k][s]={'guide':1,'medoid':0}
        x=compute(d,p,pp,y)['guide_vs']['medoid']
        self.assertEqual((x['rescues'],x['losses'],x['delta'],x['ci95']),(2,1,0,[0,0]))
        del y['as1']
        with self.assertRaises(ValueError):compute(d,p,pp,y)
    def test_test_exclusion(self):
        self.assertFalse(extract('+++ b/package/tests/fixture.py\n+hello\n'))
        self.assertTrue(extract('+++ b/package/core.py\n+hello\n'))
if __name__=='__main__':unittest.main()
