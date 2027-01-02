"""Use inputs.py first. Recreate the exact evaluated artifacts without model inference."""
from prepare import prepare
from live import *
def run():
    box=Box() if '--execute' in sys.argv else None
    pre={r['id']:r for r in rows(here/'pre.jsonl')}
    cases={r['instance_id']:r for r in load('screen.json')}
    edits=load(here/'edits.json')
    outcomes={r['id']:r['checks'] for r in rows(here/'accept.jsonl')}
    if '--all' in sys.argv:
        for r in rows(here/'remainder.jsonl'):
            assert set(outcomes[r['id']]).isdisjoint(r['checks'])
            outcomes[r['id']].update(r['checks'])
    n=0;executed=0;diffs=[]
    for r in rows(here/'lock.jsonl'):
        i=r['id']
        x=prepare(cases[i])
        assert all(x[k]==pre[i][k] for k in ('start','end','archive','new','old','path'))
        assert sha(prompt(x))==r['prompt']
        assert set(edits[i])==set(r['checks'])
        ids={}
        for slot in r['slots']:
            key=slot['key']
            if key is None:continue
            status,src,bag=edit(x,edits[i][key])
            assert status=='valid' and sha(src)==key
            assert sorted(ids.setdefault(a,len(ids)) for a in sorted(bag))==slot['atoms']
        for k,v in edits[i].items():
            _,src,_=edit(x,v)
            assert sha(src)==k
            n+=1
            if not box:continue
            for stage,reference,changes in [('old',r['checks'],{}),('new',outcomes[i],x['tests'])]:
                if k not in reference:continue
                res=box.check(i,x[stage],dict(changes,**{x['path']:src}))
                executed+=1
                if reference[k]['code']!=res['code']:
                    diffs.append((i,k,stage,res['code'],reference[k]['code']))
    if box:box.close()
    print(n,'distinct sources verified;',executed,'tests rerun;',diffs)
    assert not diffs
if __name__=='__main__':run()
