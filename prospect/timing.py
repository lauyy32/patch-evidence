"""Isolated extraction of generation time and test-name hashes for the archive broker."""
from ingest import *


def signature(x):
    if isinstance(x,str):
        try:x=json.loads(x)
        except ValueError:return []
    return sorted(set(sha(t)[:20] for t in x if isinstance(t,str) and '::' in t)) if isinstance(x,list) else []


def project(args):
    path,tag,idx,folder=args
    with tarfile.open(path,'r|gz') as z,gzip.open(folder/f'clock_{tag}_{idx}.gz','wt') as f:
        for m in z:
            if not m.isfile() or not m.name.endswith('.json'):continue
            raw=z.extractfile(m).read()
            j=json.loads(raw.split(b',\n  "prompt_token_ids":',1)[0]+b'}') if b',\n  "prompt_token_ids":' in raw else json.loads(raw)
            stamps=[x.get('timestamp') for x in j['messages'] if isinstance(x.get('timestamp'),(float,int))]
            span=round(max(stamps)-min(stamps),3) if stamps else 0
            print(json.dumps([sha(m.name[:-5]),span,signature(j['instance'].get('FAIL_TO_PASS')),
                              signature(j['instance'].get('PASS_TO_PASS'))]),file=f)
    print(tag,idx,flush=True)


if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(project,jobs(Path(sys.argv[1]))))
