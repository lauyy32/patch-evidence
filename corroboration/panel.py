"""Extract only anonymous incidence and model provenance. No trajectory or test fields."""
from pathlib import Path
from collections import defaultdict, Counter
import gzip, hashlib, json, sys

D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'selection'))
from prepare import sources, exclusions
from edits import parse

def extract(raw,dest,grade=False):
    import pyarrow.parquet as pq
    skipped=exclusions()
    for name in ['dev','test']:
        rows=defaultdict(list)
        flow=Counter()
        cols=['instance_id','repo','agent_config_id','canonical_model','company','run_index','model_patch']
        if grade:cols.append('resolved')
        for file in sources(raw,name):
            for b in pq.ParquetFile(file).iter_batches(columns=cols,batch_size=12):
                for x in b.to_pylist():
                    flow['seen']+=1
                    repo=x['repo']
                    if name=='test' and repo.lower() in skipped:
                        flow['old']+=1
                        continue
                    patch=x['model_patch'] or ''
                    if not patch.strip() or len(patch.encode())>250000:
                        flow['invalid']+=1
                        continue
                    key=(x['agent_config_id'], x['run_index'],x['company'],x['canonical_model'])
                    rows[repo,x['instance_id']].append((*key,x['resolved'] if grade else patch))
        data=[]
        for (repo,t),pool in sorted(rows.items()):
            atoms={}
            packed=[]
            assert len({q[:2] for q in pool})==len(pool)
            for config,run,company,model,val in sorted(pool):
                if grade:
                    assert val in (0,1)
                    packed.append([config,run,val])
                else:
                    sig=hashlib.sha256(val.encode()).hexdigest()[:24]
                    edits=parse(val)[0]['edit']
                    ids=[atoms.setdefault(k,len(atoms)) for k in sorted(edits)]
                    packed.append([config,run,company,model,sig,sorted(ids)])
            data.append(json.dumps([repo,t,packed],separators=(',',':')))

        file=Path(dest)/(('y_' if grade else 'x_')+name+'.gz')
        file.write_bytes(gzip.compress(('\n'.join(data)+'\n').encode(),mtime=0))
        print(name,len(rows),len({r for r,t in rows}),flow,file.stat().st_size,flush=True)
if __name__=='__main__':
    extract(*sys.argv[1:3],grade='--grade' in sys.argv)
