"""Read only published boolean outcomes. No source, test or message data are retained."""
import concurrent.futures as cf
import json, http.client, re, time, hashlib, threading, sys
from pathlib import Path
from urllib.request import urlopen

REV = 'e5982b988ff41c5d69537ef480425d0cdc3e384e'
UPSTREAM = 'cla7aye15I4nd/PVBench'
local = threading.local()


def key(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def records(items):
    files = set(x[0] for x in items)
    for path in sorted(files):
        if '/gentest/' not in path or not path.endswith(':gen1.json'):
            continue
        case, name = path.split('/')[-2:]
        agent, model, slot, _ = name.split(':')
        result = f'artifacts/eval/{agent}/{case}:{model}:{slot}:post.json'
        validations = [path.replace('gen1.json',f'gen{i}.json') for i in (1,2,3)]
        assert result in files and all(x in files for x in validations)
        valid = [p.rsplit('/',1)[0]+f'/dev:gen{i}.valid' in files for i,p in enumerate(validations,1)]
        yield [key(case.split('-')[0]),key(case),key(path),agent,int(slot),*map(int,valid)],validations,result


def boolean(path):
    for retry in range(5):
        try:
            if not getattr(local,'c',None):
                local.c = http.client.HTTPSConnection('raw.githubusercontent.com',timeout=24)
            local.c.request('GET','/'+UPSTREAM+'/'+REV+'/'+path)
            resp = local.c.getresponse()
            if resp.status!=200:
                raise IOError(resp.status)
            # Only project the archived Boolean. Never evaluate any artifact.
            value = json.loads(resp.read())['result']
            assert type(value)==bool
            return int(value)
        except Exception:
            if getattr(local,'c',None):
                local.c.close()
            local.c = None
            time.sleep(2**retry)
    return None


def run(folder,phase):
    assert phase in ('checks','grade')
    folder = Path(folder)
    index = folder/'pv_index.json'
    if not index.exists():
        d = json.load(urlopen(f'https://api.github.com/repos/{UPSTREAM}/git/trees/{REV}?recursive=1'))
        assert not d['truncated']
        index.write_text(json.dumps([d['sha'],[(a['path'],a['size']) for a in d['tree']
                              if a['path'].startswith('artifacts/eval/') and a['type']=='blob']]))
    rev,files = json.loads(index.read_bytes())
    assert rev==REV
    dest = folder/('pv_'+phase+'.jsonl')
    done = {json.loads(x)[2] for x in dest.read_text().splitlines()} if dest.exists() else set()
    rows = [(meta,refs if phase=='checks' else [out]) for meta,refs,out in records(files) if meta[2] not in done]
    def fetch(job):
        meta,paths = job
        return meta+[boolean(p) for p in paths]
    with cf.ThreadPoolExecutor(8) as pool, dest.open('a',encoding='utf8') as f:
        for i,row in enumerate(pool.map(fetch,rows)):
            if None not in row:
                print(json.dumps(row),file=f,flush=True)
            if i%100==0: print(i,flush=True)


if __name__=='__main__':
    run(*sys.argv[1:])
