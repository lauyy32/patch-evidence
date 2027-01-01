"""Cache historical test metadata once per task, outside the repository."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import gzip, json, sys, tarfile
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'prospect'))
from ingest import jobs


def fetch(path):
    result={}
    with tarfile.open(path,'r|gz') as z:
        for m in z:
            if not m.isfile() or not m.name.endswith('.json'):continue
            raw=z.extractfile(m).read()
            body=raw.split(b',\n  "prompt_token_ids":',1)[0]
            j=json.loads(body+b'}' if len(body)<len(raw) else body)
            t=j['instance_id']
            x={k:j['instance'].get(k) for k in ['PASS_TO_PASS','test_patch']}
            assert result.setdefault(t,x)==x, t
    return result


if __name__=='__main__':
    tasks={}
    with ProcessPoolExecutor(3) as ex:
        for g in ex.map(fetch,[f for f,*_ in jobs(Path(sys.argv[1]))]):
            for t,x in g.items():
                assert tasks.setdefault(t,x)==x,t
    print(len(tasks))
    with gzip.open(sys.argv[2],'wt') as f:json.dump(tasks,f)
