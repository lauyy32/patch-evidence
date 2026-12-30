"""Read historical grades. Test grades require a sealed prediction table and source manifests."""
import csv, gzip, json, sys
from prepare import ROOT, sources, sha, compress

def check(name):
    path=ROOT/name
    obj=json.loads(path.read_bytes())
    required={'design.lock':{'test.csv.gz','test_sources.json','learn.py','PLAN.md','grade.py'},
              'predictions.lock':{'design.lock','predictions.csv','support.json'},
              'results.lock':{'predictions.lock','test_y.csv.gz','effects.csv'}}
    assert required[name]<=set(obj)
    for key,digest in obj.items():
        assert sha((ROOT/key).read_bytes())==digest,key

def obtain(raw,split):
    import pyarrow.parquet as pq
    if not __debug__:
        raise RuntimeError("assertions required")
    if split=='test':
        check("design.lock")
        check("predictions.lock")
    else:
        assert split=='dev'
    expected=json.loads((ROOT/(split+'_sources.json')).read_bytes())
    paths=sources(raw,split)
    assert {p.name:sha(p.read_bytes()) for p in paths}==expected
    with gzip.open(ROOT/(split+'.csv.gz'),'rt',encoding='utf8') as f:
        rows=list(csv.DictReader(f))
    want={r['id']:(r['task'],r['system'],int(r['run'])) for r in rows}
    got={}
    for path in paths:
        for r in pq.read_table(path,columns=['trajectory_id','instance_id','agent_config_id','run_index','resolved']).to_pylist():
            i=r['trajectory_id']
            if i in want:
                assert i not in got and want[i]==(r['instance_id'],r['agent_config_id'],r['run_index'])
                assert type(r['resolved'])==int and r['resolved'] in (0,1)
                got[i]=r['resolved']
    assert got.keys()==want.keys() and len(rows)==len(got)
    target=ROOT/(split+'_y.csv.gz')
    assert not target.exists()
    compress(target,[['id','resolved']]+[[k,v] for k,v in sorted(got.items())])
    print(split,len(got))

if __name__=='__main__':
    obtain(*sys.argv[1:])
