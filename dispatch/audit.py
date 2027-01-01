"""Check all primary decisions against the portable candidate matrices."""
from base import *
def run():
    sol=table('solved.csv.gz')
    slots={x['id']:x for x in sol}
    assert len(slots)==len(sol)==6501
    assert sum(x['solved']=='-1' for x in sol)==4
    pairs=table('longtail_lock.csv.gz')
    rows=pairs[::2]
    mats=[p for t in zip(*(load('matrix%d.gz'%j) for j in range(3))) for p in t]
    assert len(rows)==len(mats)==591
    assert len({x['repo'] for x in rows})==127
    assert len({x['task'] for x in rows})==197
    seen=defaultdict(set)
    for x in sol:
        if x['valid']=='1':seen[x['task'],x['run']].add(x['id'])
    for v,p in zip(rows,mats):
        assert {x[0] for x in p}==seen[v['task'],v['run']]
        assert [x[0] for x in p]==sorted(x[0] for x in p)
        for j,m in enumerate(['ao','ptv','j','ht','omit','sct','spectral']):
            for k,i in [('',None),('words_',7),('api_',12),('brief_',16)]:
                h=max(p,key=lambda r:round(r[2][j]+(.25*r[2][i] if i else 0),9))[0]
                assert h==v[k+m]
    saved=table('family_picks.csv.gz')
    assert len(saved)==len(set((x['task'],x['model']) for x in saved))==2167
    for row in saved:
        for k in list(row)[4:]:
            if not int(row['n']):assert row[k]=='-'
            else:
                x=slots[row[k]]
                assert x['valid']=='1' and all(x[m]==row[m] for m in ('task','model','provider'))
    prev=old()
    names={x['repo'].split('/')[-1] for x in rows}
    assert not names & prev
    data=load('public.gz')
    assert not {x[0].split('/')[-1] for x in data}&(prev|names)
    for r,f,t,v,cards,q,picks,resp in data:
        assert len(v)==len(set(v))==len(cards)==len(resp)
        assert all(len(x)==q for x in resp)
        assert all(cards[picks['count']]) and picks['count']==picks['diagnostic']
    print('16548 mixed-pool choices recovered, all within-model picks eligible, split checks passed')
if __name__=='__main__':run()
