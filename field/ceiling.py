"""Post-reveal diagnosis only. No input to policy, baseline or primary cost."""
from meter import *
def complete():
    box=Box()
    for r in rows(here/'accept.jsonl'):
        i=r['id']
        x=load('inputs/'+i)
        tests=load('sealed/'+i)
        cs=load('candidates/'+i)
        rest={}
        for k,src in cs.items():
            if k not in r['checks']:
                assert sha(src)==k
                rest[k]=box.check(i,x['new'],dict(tests,**{x['path']:src}))
        append('remainder.jsonl',dict(id=i,checks=rest))
    box.close()
def summarize():
    a=rows(here/'accept.jsonl')
    b=rows(here/'remainder.jsonl')
    z=rows(here/'lock.jsonl')
    assert len(a)==len(b)==len(z)
    curve=[0]*8
    missed=[]
    dead=[]
    for r,x,y in zip(z,a,b):
        assert r['id']==x['id']==y['id']
        assert set(x['checks']).isdisjoint(y['checks'])
        results=dict(x['checks'],**y['checks'])
        assert set(results)==set(r['checks'])
        ok={k for k,v in results.items() if v['code']==0}
        sl=r['slots']
        good=[j for j,s in enumerate(sl) if s['key'] in ok]
        j,k,q=r['plans']['main']
        if good and (j<0 or j not in good):missed.append((r['id'],good,k))
        if k==8 and not good:dead.append(r['id'])
        for t in range(8):curve[t]+=int(bool(good) and min(good)<=t)
    print('Oracle pass@k',curve,'missed',missed,'unsolved at full horizon',len(dead))
    print('Additional checks and seconds',sum(len(r['checks']) for r in b),
           sum(s['seconds'] for r in b for s in r['checks'].values()))
if __name__=='__main__':
    import sys
    if '--execute' in sys.argv:
        assert not Path('remainder.jsonl').exists()
        complete()
    else:summarize()
