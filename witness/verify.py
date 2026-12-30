"""Round 19 offline audit entry point. Python standard library only."""
import os
from pathlib import Path
from pipeline import load, test
from audit19 import alternative
import grade
import extension
import mechanism
import support
def main():
    os.chdir(Path(__file__).resolve().parent)
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    grade.check('results.lock')
    load_obs=load('obs.json')
    base=load('base19.json')
    pilot=load('pilot.json')
    d=load('cohort.json')
    pools=test()
    assert len(pools)==55 and len(set(d[k]['repo'] for k in pools))==40
    assert len(extension.panels())==54 and len(extension.active())==42
    assert not set(Path('prior.txt').read_text().splitlines()).intersection(d[k]['repo'].lower() for k in pools)
    for k,g in pools.items():
        pilots=[a['h'] for a in g['shadow']]
        ids={a['h'] for p in g['target'].values() for a in p}
        assert not ids.intersection(pilots) and len(pilots)==len(set(pilots))
        assert all(len({a['h'] for a in p})>=2 for p in g['target'].values())
        assert set(load_obs[k])==(ids if 'F' in base[k] else set())
        assert set(pilot[k])==(set(pilots) if 'F' in base[k] else set())
    assert dict(alternative(load('execution.json')))==load('sensitivity.json')
    grade.main('verify')
    mechanism.main(False)
    support.support()
if __name__=='__main__':
    main()
