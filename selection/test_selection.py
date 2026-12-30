"""Synthetic regression tests. No candidate code is imported or executed."""
import json, unittest
from prepare import events, one_task, META
from checks import summarize
from edits import parse, comparison

def patch(name,value):
    return f'diff --git a/{name} b/{name}\n--- a/{name}\n+++ b/{name}\n@@ -1 +1 @@\n-old\n+{value}\n'

class Tests(unittest.TestCase):
    def test_isolation(self):
        tool={'type':'tool_call','input':{'command':'pytest'}}
        d={'evaluation':{'resolved':1},'events':[tool,{'type':'assistant_message','content':'pass'}]}
        self.assertEqual(events(json.dumps(d)),[tool])
        d['evaluation']['resolved']=0
        self.assertEqual(events(json.dumps(d)),[tool])

    def test_signed_and_test(self):
        x,m=parse(patch('a.rs','new')+patch('a_test.go','b')+patch('test/foo.py','1'))
        self.assertEqual(x['files'],{'a.rs'})
        self.assertEqual(x['old'],{('a.rs','old')})
        self.assertEqual(m['tests'],4)
        y,_=parse(patch('a.rs','other'))
        v=comparison(y,[x,x,y],'out_')
        self.assertEqual(v['miss_out_new'],1)
        self.assertEqual(v['miss_out_old'],0)
        self.assertEqual(v['unique_out_new'],0)

    def test_bank(self):
        rows=[('q','r','go',s,t,s+str(t),h,patch('a.go',h)) for s,t,h in
              [('A',0,'x'),('A',1,'x'),('A',2,'y'),('B',0,'y'),('C',0,'z'),('C',1,'x')]]
        out=one_task(rows)
        self.assertEqual(len(out),5)
        self.assertEqual(out[0][0][-1],2)
        self.assertEqual(out[0][1]['near_out_new'],0)
        self.assertEqual(out[0][1]['near_in_new'],1)
        self.assertEqual(out[2][1]['near_out_new'],1)

    def test_runners(self):
        for command,msg,expected in [
            ('go test ./...', 'ok  my/pkg  0.3s\nFAIL x',0),
            ('cargo test', 'test result: ok. 1 passed; 0 failed',1),
            ('npm test', 'Tests:  42 passed, 42 total',1),
            ('mvn test','Tests run: 2, Failures: 0, Errors: 0, Skipped: 0',1)]:
            ev=[dict(type='tool_call',tool='shell',input={'command':command},tool_call_id='x'),
                dict(type='tool_result',content=msg,tool_call_id='x')]
            self.assertEqual(summarize(ev,set())['last_green'],expected)

    def test_feature_isolation(self):
        from learn import columns, pairs
        rows=[('q','r','go','A',i,str(i),h,patch('a.go',h)) for i,h in enumerate('xyz')]
        a=[dict(**dict(zip(META,m)),**f,log_last_green=0) for m,f in one_task(rows)]
        self.assertFalse(any('_out_' in k for k in columns(a,'local')))
        self.assertTrue(all(not k.startswith('log_') for k in columns(a,'panel')))
        self.assertEqual(columns(a,'panel'),columns(a,'panel_point'))
        self.assertTrue(set(columns(a,'panel_sim'))<set(columns(a,'panel')))
        i,j,w=pairs(a,[1,0,0])
        self.assertEqual(set(zip(i,j)),{(0,1),(1,0),(0,2),(2,0)})
        self.assertTrue(all(w==1))

if __name__=='__main__':
    unittest.main()
