import unittest
from synthesis import *
def build(src,a,b,issue='',clients=[]):
 return synthesize(src,issue,clients,[('a',a,1),('b',b,1)])
def decide(o,m='evidence'):return compare(0,1,o['evidence'],m)
class Checks(unittest.TestCase):
 def test_explicit(self):
  s='def size(n):return n'
  a=build(s,s,s+'+1','assert size(2)==3')
  self.assertEqual(decide(a),-1);self.assertTrue(a['divergences'])
  self.assertEqual(compare(1,0,a['evidence']),1)
 def test_independent(self):
  s='def size(n):return n'
  self.assertEqual(decide(build(s,s,s+'+1')),0)
  self.assertEqual(decide(build(s,s,s+'+1',clients=[('test.py','assert size(3)==3')])),1)
  self.assertEqual(decide(build(s,s,s+'+1',clients=[('test.py','assert size(3)==4')])),0)
 def test_conflict(self):
  s='def size(n):return n'
  self.assertEqual(decide(build(s,s,s+'+1','assert size(2)==3',[('test.py','assert size(3)==3')])),0)
 def test_caller(self):
  s='def inner(x):return 1,2\ndef client():a,b=inner(1)'
  self.assertEqual(decide(build(s,s,s.replace('1,2','1,2,3'))),1)
  self.assertEqual(decide(build(s,s,s.replace('1,2','1,2,3').replace('a,b','a,b,c'))),0)
 def test_bind(self):
  s='def inner(x):return 1\ndef client():return inner(x=2)'
  self.assertEqual(decide(build(s,s,s.replace('inner(x):','inner(y):'))),1)
 def test_guard(self):
  s='def run(x):\n if x is None:return None\n return 3'
  o=build(s,s,s.replace('x is None','not x'));self.assertTrue(o['divergences']);self.assertEqual(decide(o),0)
 def test_relevance(self):
  s='def wrap(width):return 1'
  o=build(s,s,s+'+width','The parameter '+chr(96)+'width'+chr(96)+' is ignored')
  self.assertEqual(decide(o),-1);self.assertEqual(decide(o,'strict'),0)
  self.assertEqual(decide(o,'perturb'),-1)
 def test_opaque(self):
  f=ast.parse('def fn(x):return dangerous(x)').body[0]
  self.assertIsNone(observe(f,[0],{})[0])
 def test_old(self):
  p='--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-x\n+y\n'
  self.assertEqual(apply('x\n',p,'a.py')[0],'y\n')
  with self.assertRaises(ValueError):apply('z\n',p,'a.py')
if __name__=='__main__':unittest.main()
