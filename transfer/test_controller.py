import json,csv,gzip
from collections import defaultdict
from controller import order,select,adaptive,triage
from rank26 import D,inputs
from evaluate import collect
from budget import route

def test():
    queue=list(csv.DictReader(open(D/'queue.csv')))
    groups=defaultdict(list)
    for (r,t),group in inputs().items():
        for x in group:groups[r].append((t,x['key'],x['agent'],x['atoms'],True))
    for r,g in groups.items():
        result=triage(g)
        expect=[a['id'] for a in sorted(queue,key=lambda q:int(q['ptv'])) if a['repo']==r][:len(g)//5]
        assert result==expect
    db=json.loads((D.parent/'recheck/support.json').read_bytes())
    old=defaultdict(list)
    correct={}
    for q in csv.DictReader(open(D.parent/'prospect/security.csv')):
        k=q['id']
        old[q['project']].append((q['task'],k,q['agent'],set(db[k][2]),q['v1']==q['v2']==q['v3']=='1'))
        correct[k]=int(q['post'])
    review=[k for g in old.values() for k in triage(g,extra_screen=True)]
    assert len(review)==191 and sum(correct[k] for k in review)==115
    summaries={r['task']:r for r in csv.DictReader(open(D/'positions.csv'))}
    count=0
    for src in ['prior','fresh']:
        for repo,t,z,y in collect(src):
            pool=[set(x[2]) if x[1] else None for x in z]
            for mode in ['static','old']:
                w=select(pool,(lambda i:z[i][4]) if mode=='old' else None)
                assert int(w>=0 and y[w][0])==int(summaries[t][mode+'_ptv'])
            a=[q for q in z if q[0]]
            called=[]
            def check(i):
                assert i not in called
                called.append(i)
                return z[i][4]
            w,n,cache=adaptive(pool.__getitem__,check,len(a))
            assert (w,n,called)==route(a,'ptv','supported',4)
            count+=1
    print('verified controller',count,len(groups),len(old))

if __name__=='__main__':test()
