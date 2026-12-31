import unittest
import itertools
import json
import hashlib
from pathlib import Path
from grade import results
from certificate import elect,last,matrix,bound,sim
from operate import certified,decide_next
from run import *
from cspa import serve

class Review(unittest.TestCase):
    def test_blind_hashes(self):
        for f,digest in json.loads((ROOT/'predictions.lock').read_bytes()).items():
            if f.endswith('.py') or f.endswith('_pred.gz'):
                self.assertEqual(hashlib.sha256((ROOT/f).read_bytes()).hexdigest(),digest)

    def test_bound_attained(self):
        sets=[set(),{1},{2},{1,2},{1,3}]
        g=matrix(sets)
        for i,j in itertools.permutations(range(len(sets)),2):
            gain=max(sim(sets[j],s)-sim(sets[i],s) for s in sets)
            self.assertEqual(gain,bound(sets,g,i,j,'metric'))

    def test_small_universe(self):
        sets=[set(),{1},{2},{1,2}]
        for old in itertools.combinations_with_replacement(sets,3):
            for bank in itertools.product(sets+[None],repeat=3):
                funcs=[lambda v=v:v for v in bank]
                a,m=elect(old,funcs)
                b,u=elect(old,funcs,'unit')
                self.assertEqual(a,b)
                self.assertEqual(a,elect(old,funcs,'full')[0])
                self.assertLessEqual(m,u)

    def test_fifth(self):
        sets=[set(),{1},{2},{1,2}]
        for old in itertools.product(sets,repeat=4):
            self.assertIsNone(last(old,.5,.6))
            i=last(old,.6,.5)
            if i is None:continue
            for x in sets:
                s=[sum(row)+sim(a,x) for a,row in zip(old,matrix(old))]
                self.assertEqual(i,s.index(max(s)))

    def test_no_fetch(self):
        def fail():raise AssertionError('bought a disallowed voter')
        diff='--- a/f.py\n+++ b/f.py\n@@ -1 +1 @@\n-a\n+b'
        self.assertEqual(certified(['',diff,diff],[fail]*10),dict(position=1,additional_calls=0))
        self.assertEqual(certified([''],[fail])['position'],-1)
        out=decide_next([(diff,'{}')]*4,'opus-5',lambda name:fail(),remaining=0)
        self.assertEqual(out['additional_calls'],0)
        self.assertEqual(out['position'],0)

    def test_pre_action(self):
        rng=np.random.default_rng(91)
        for _ in range(10):
            rows=[[1,list(rng.random(15)),[i%2],[i],[1]] for i in range(6)]
            def vec(x):
                return features(evidence(x),np.arange(5)[None,:],np.array([[0]*4+[1]]),np.array([.6,.4]))[3]
            np.testing.assert_array_equal(vec(rows[:5]),vec(rows[:4]+rows[5:]))
            np.testing.assert_array_equal(vec(rows[:5]),vec(rows[:4]+[[0,[0]*15,[],[],[]]]))

    def test_no_grade_selection(self):
        a=load(ROOT/'multi_pred.gz')
        s=load(ROOT/'multi_slots.gz')
        for k in a:
            x=results(s[k],a[k],False)
            for name in ('all_direct','all_priority','all_equal','all_center'):
                for j in (2,3,4):
                    np.testing.assert_array_equal(x['all_cspa'][j],x[name][j])

def frozen_operating_test(folder):
    d=json.loads((ROOT/'model.json').read_bytes())
    h=np.array(d['history'])
    model=[np.array(x) for x in d['models']]
    policy=[np.array(x) for x in d['policy']]
    for group in ('multi','reserve','overlap'):
        predictions=load(ROOT/(group+'_pred.gz'))
        for k,t in load(folder/(group+'.gz')).items():
            slots=ordered(t,SHARED)
            for j,(ids,pick) in enumerate(zip(*predictions[k]['table']['route_cspa'])):
                prefix=[slots[i][0] for i in range(5) if i!=j]
                a,b,cost=serve(prefix,0,h,model,policy,lambda i:(slots[5*i+j][0],1))
                assert a==(-1 if ids<0 else ids%8)
                assert cost==int(ids>=0)
                assert b==pick or b==-1 and not any(z[0] for z in prefix)
if __name__=='__main__':
    if len(sys.argv)>1:frozen_operating_test(Path(sys.argv.pop()))
    unittest.main()
