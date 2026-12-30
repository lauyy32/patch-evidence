"""Freeze pre-pilot inputs. Create in an isolated run directory only."""
from execute import *
def lock(name,files):
    assert not P(name).exists()
    dump(name,{p.as_posix():sha(p.read_bytes()) for p in files})
def freeze():
    assert not P('design.lock').exists()
    d=load('cohort.json')
    keys=[k for k,v in d.items() if v['split']=='test']
    assert len(keys)==55 and len({d[k]['repo'] for k in keys})==40
    assert not {d[k]['repo'].lower() for k in keys}.intersection(P('prior.txt').read_text().splitlines())
    results={k:stable(load(P('base',k+'.json'))['base']) if cases(k) else [] for k in keys}
    dump('base19.json',results)
    for k in keys:
        assert sha(P('issues',k).read_bytes())==d[k]['issue']
        for a in load('pools.json')[k]['shadow']+[x for g in load('pools.json')[k]['target'].values() for x in g]:
            assert sha(P('diffs',a['h']).read_bytes())==a['h']
    for i,(k,pos,h) in enumerate(load('panels.json')):
        assert h==sha(P('panels',str(i)+'.txt').read_bytes())
        assert 0<=load('direct'+str(i//18)+'.json')[str(i)]<len(pos)
    lock('design.lock',[P(p) for p in ('freeze.py PLAN.md CARD.md prior.txt fetch.py sources.py assemble.py execute.py worker.py decide.py direct.py packages.txt panels.json base19.json cohort.json pools.json input_hashes.json direct0.json direct1.json direct2.json').split()]+list(P('cards').glob('*.py'))+list(P('.').glob('Dockerfile*')))
    print('Frozen',len(results),sum('F' in o for o in results.values()))
if __name__=='__main__':freeze()
