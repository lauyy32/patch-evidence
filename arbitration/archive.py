"""Build numerical evidence from the frozen Round 20 shards. No patch execution."""
import sys, re, gzip, json, hashlib, csv
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'selection'))
from prepare import exclusions, sources, sha, events
from edits import parse
from checks import summarize

def dump(file,obj):
    raw=(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()
    Path(file).write_bytes(gzip.compress(raw,mtime=0))
def load(file):
    return json.loads(gzip.decompress(Path(file).read_bytes()))

def read(raw,part,columns):
    import pyarrow.parquet as pq
    hashes=json.loads((ROOT.parent/'selection'/(part+'_sources.json')).read_bytes())
    for file in sources(raw,part):
        assert sha(file.read_bytes())==hashes[file.name]
        for batch in pq.ParquetFile(file).iter_batches(batch_size=10,columns=columns):
            yield from batch.to_pylist()

def info(diff,log,ids):
    ok=bool(diff.strip()) and len(diff.encode())<=250000
    x,s=parse(diff if ok else '')
    checks=summarize(events(log),x['files'])
    # Keys are local to a task. No text or held-out outcomes.
    enc=lambda field:sorted(ids.setdefault((field,k),len(ids)) for k in sorted(x[field]))
    return [int(ok),[s[k] for k in ('files','plus','minus','tests','other','hunks','size','distinct')]+
            [checks[k] for k in ('green_fraction','last_green','last_red','final_edit_green','red_to_green','test_calls','edit_calls')],
            enc('edit'),enc('old'),enc('files')]

def prepare(raw,folder):
    excluded=exclusions()
    hist=set()
    for part in ('dev','test'):
        obj={}
        dicts=defaultdict(dict)
        for r in read(raw,part,['repo','instance_id','programming_language','agent_config_id','run_index','trajectory','model_patch','trajectory_id']):
            k=r['instance_id']; a=r['agent_config_id']; i=r['run_index']
            repo=r['repo'].lower()
            if part=='dev':hist.add(repo)
            group='spring' if part=='dev' else ('multi' if repo not in excluded else ('overlap' if repo in hist else 'reserve'))
            item=obj.setdefault(k,dict(repo=repo,lang=r['programming_language'],group=group,slots={}))
            assert item['group']==group and item['repo']==repo
            log=r['trajectory']
            m=re.search(r'(?<!\\)"usage"\s*:\s*(?=\{)',log)
            u=json.JSONDecoder().raw_decode(log,m.end())[0]
            assert 'tokens' in u and 'cost_usd' in u
            cost=[u['cost_usd'],u['tokens'].get('total'),u.get('wall_time_seconds')]
            v=info(r['model_patch'] or '',log,dicts[k])
            slot=item['slots'].setdefault(a,[None]*5)
            assert slot[i] is None
            slot[i]=[v,cost,sha(r['trajectory_id'].encode())]
        for g in sorted({t['group'] for t in obj.values()}):
            sub={k:t for k,t in obj.items() if t['group']==g}
            dump(folder/(g+'.gz'),sub)
            print(g,len(sub),len(set(t['repo'] for t in sub.values())),flush=True)

def grades(raw,folder,group):
    items=load(folder/(group+'.gz'))
    d={}
    for r in read(raw,'dev' if group=='spring' else 'test',['instance_id','trajectory_id','resolved']):
        if r['instance_id'] in items:
            key=sha(r['trajectory_id'].encode())
            assert key not in d and r['resolved'] in (0,1)
            d[key]=r['resolved']
    expected=[z[2] for t in items.values() for row in t['slots'].values() for z in row if z]
    assert len(expected)==len(d) and set(expected)==set(d)
    dump(folder/(group+'_y.gz'),d)
if __name__=='__main__':
    raw,folder,mode=sys.argv[1:]
    if mode=='prepare':prepare(raw,Path(folder))
    else:grades(raw,Path(folder),mode)
