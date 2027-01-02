"""Run only after committing the prediction ledger."""
from meter import *
if __name__=='__main__':
    raw=Path('lock.jsonl').read_bytes()
    assert subprocess.check_output(['git','-C',str(here),'show','HEAD:field/lock.jsonl'])==raw
    locked=rows('lock.jsonl')
    assert [r['id'] for r in locked]==load('eligible.json')
    assert subprocess.check_output(['git','-C',str(here),'show','HEAD:field/extras.json'])==Path('extras.json').read_bytes()
    extras=load('extras.json')
    done={r['id'] for r in rows('accept.jsonl')}
    box=Box()
    append('evaluation.jsonl',dict(boot=box.boot,lock=sha(raw)))
    for row in locked:
        i=row['id']
        if i in done:continue
        x=load('inputs/'+i)
        tests=load('sealed/'+i)
        candidates=load('candidates/'+i)
        assert x['path'] not in tests
        seen={}
        for j,k,q in dict(row['plans'],**extras[i]).values():
            if j<0:continue
            key=row['slots'][j]['key']
            if key not in seen:
                src=candidates[key]
                assert sha(src)==key
                seen[key]=box.check(i,x['new'],dict(tests,**{x['path']:src}))
        append('accept.jsonl',dict(id=i,checks=seen))
    box.close()
