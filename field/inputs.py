"""Rehydrate the input pool from the pinned public parquet and local source archives."""
from meter import *
import pyarrow.parquet as pq
import zipfile
f=Path('SWE-rebench-filtered-00000-of-00001.parquet')
assert sha(f.read_bytes())=='b2f037217a849732bf2e9b9d2b59d11561d03b4191a55c3142e1e58248817cfa'
fields=['instance_id','repo','base_commit','problem_statement','patch','test_patch']
z={r['instance_id']:r for r in pq.read_table(f,columns=fields).to_pylist()}
prior=set(load(here/'prior.json'))
pool=[]
archive={r['id']:r.get('archive') for r in rows(here/'pre.jsonl')}
for task in load(here/'screen.json'):
    i=task['instance_id']
    assert all(z[i][k]==task[k] for k in fields[:3])
    repo=task['repo'].lower()
    assert repo not in prior and repo.split('/')[-1] not in {p.split('/')[-1] for p in prior}
    if archive[i]:assert sha(Path('src',i+'.tgz').read_bytes())==archive[i]
    pool.append(dict(z[i],path=task['path']))
save('screen.json',pool)
Path('deps').mkdir(exist_ok=True)
for name,digest in load(here/'wheels.json').items():
    whl=Path('wheels',name)
    assert sha(whl.read_bytes())==digest
    with zipfile.ZipFile(whl) as z:z.extractall('deps')
