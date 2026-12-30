"""Post-unblinding five-attempt comparison. No learned models or outcome-based tuning."""
from itertools import combinations
from pathlib import Path
from collections import defaultdict
import csv, gzip, io, json, random, sys
from prepare import ROOT, sources, exclusions, sha, compress
from edits import parse, jaccard
import numpy as np

# Every one of the 16 configurations receives equal total weight in both designs.
N=16
K=5
SUBSETS=np.array(list(combinations(range(N),K)))
def build(raw):
    import pyarrow.parquet as pq
    from outcomes import check
    check('results.lock')
    paths=sources(raw,'test')
    assert {p.name:sha(p.read_bytes()) for p in paths}==json.loads((ROOT/'test_sources.json').read_bytes())
    skip=exclusions()
    entries=defaultdict(dict)
    with gzip.open(ROOT/'test_y.csv.gz','rt',encoding='utf8') as f:
        labels={r['id']:int(r['resolved']) for r in csv.DictReader(f)}
    configurations=set()
    for f in paths:
        for b in pq.ParquetFile(f).iter_batches(columns=['repo','instance_id','trajectory_id','agent_config_id','run_index','model_patch','resolved'],batch_size=16):
            for r in b.to_pylist():
                if r['repo'].lower() in skip:
                    continue
                key=(r['agent_config_id'],r['run_index'])
                t=(r['repo'],r['instance_id'])
                assert key not in entries[t]
                configurations.add(key[0])
                diff=r['model_patch'] or ''
                valid=bool(diff.strip()) and len(diff.encode())<=250000
                if valid:
                    assert r['resolved'] in (0,1)
                    if r['trajectory_id'] in labels:
                        assert labels.pop(r['trajectory_id'])==r['resolved']
                entries[t][key]=(parse(diff)[0]['edit'] if valid else None, r['resolved'] if valid else -1)
    assert len(configurations)==N and len(entries)==82 and not labels
    out={}
    for (repo,task),values in sorted(entries.items()):
        assert len(values)==N*K
        patches,y=zip(*(values[s,i] for s in sorted(configurations) for i in range(K)))
        # Upper triangle of similarity. Invalid attempts consume a slot but cannot win.
        sims=[round(jaccard(a,b),7) if a is not None and b is not None else 0
              for i,a in enumerate(patches) for b in patches[i+1:]]
        out[task]=[repo,y,sims]
    assert sum(v>=0 for _,y,_ in out.values() for v in y)==6427
    blob=json.dumps(dict(systems=sorted(configurations),data=out),separators=(',',':')).encode()
    with (ROOT/'budget.json.gz').open('xb') as f:
        f.write(gzip.compress(blob,mtime=0))

def score(index,matrix,grades):
    y=grades[index]
    valid=y>=0
    mass=np.zeros(y.shape,dtype=np.int64)
    for i,j in combinations(range(K),2):
        sim=matrix[index[:,i],index[:,j]]
        mass[:,i]+=sim
        mass[:,j]+=sim
    mass[~valid]=-1
    top=(mass==mass.max(axis=1,keepdims=True)) & valid
    hit=y==1
    def avg(mask):
        return (hit & mask).sum(axis=1)/mask.sum(axis=1).clip(min=1)
    return np.stack([avg(top),avg(valid),np.any(hit,axis=1).astype(float)],axis=1)

def run():
    obj=json.loads(gzip.decompress((ROOT/'budget.json.gz').read_bytes()))
    within=np.arange(N*K).reshape((N,K))
    across=(SUBSETS[:,None,:]*K+np.arange(K)[None,:,None]).reshape(-1,K)
    # Every position counts exactly C(15,4) times across sets and once within.
    assert np.all(np.bincount(across.ravel())==len(SUBSETS)*K//N)
    out=[]
    raw=[]
    for task,(repo,grades,sims) in obj['data'].items():
        y=np.array(grades)
        d=np.zeros((N*K,N*K),dtype=np.int64)
        d[np.triu_indices(N*K,1)]=np.rint(np.array(sims)*1e7).astype(np.int64)
        d=d+d.T
        a=score(within,d,y).mean(axis=0)
        b=score(across,d,y).mean(axis=0)
        # A stronger allocator selects a fixed member per quintet in hindsight over all tasks.
        raw.append((y.reshape(N,K)==1).mean(axis=1))
        out.append(dict(task=task,repo=repo,valid=int((y>=0).sum()),same=a[0],mix=b[0],
                        same_uniform=a[1],mix_uniform=b[1],same_oracle=a[2],mix_oracle=b[2]))
    fixed=np.mean(raw,axis=0)
    upper=fixed[SUBSETS].max(axis=1).mean()
    summary=dict(issues=len(out),subsets=len(SUBSETS),fixed_member_hindsight=upper,
                 fixed_member_rates=dict(zip(obj['systems'],fixed.tolist())))
    for key,rows in [('all',out),('complete',[r for r in out if r['valid']==N*K])]:
        repos=sorted({r['repo'] for r in rows})
        counts=np.array([sum(r['repo']==p for r in rows) for p in repos])
        diff=np.array([sum(r['mix']-r['same'] for r in rows if r['repo']==p) for p in repos])
        rng=random.Random(1901)
        mult=np.array([np.bincount([rng.randrange(len(repos)) for _ in repos],minlength=len(repos)) for _ in range(10000)])
        change=diff.sum()/len(rows)
        stats={k:float(np.mean([r[k] for r in rows])) for k in rows[0] if k.startswith(('same','mix'))}
        stats.update(tasks=len(rows),repos=len(repos),delta=change,
                     ci95=np.quantile((mult@diff)/(mult@counts),[.025,.975]).tolist(),
                     loo_min=float(((diff.sum()-diff)/(len(rows)-counts)).min()),
                     net_beyond_uniform=change-stats['mix_uniform']+stats['same_uniform'])
        summary[key]=stats
    f=io.StringIO()
    w=csv.DictWriter(f,fieldnames=list(out[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(out)
    return f.getvalue().encode(),(json.dumps(summary,indent=2,sort_keys=True)+'\n').encode()

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='build':
        build(sys.argv[2])
    for name,data in zip(['budget_tasks.csv','budget_summary.json'],run()):
        if len(sys.argv)>1 and sys.argv[1]=='build':
            with (ROOT/name).open('xb') as f:
                f.write(data)
        assert (ROOT/name).read_bytes()==data
    print('OK five-attempt replay')
