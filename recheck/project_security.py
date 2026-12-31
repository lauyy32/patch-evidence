"""Project archived repair submissions to within-task co-occurrences. Never run a patch."""
import concurrent.futures as cf
import sys,json,re,time,threading,http.client,hashlib
from collections import defaultdict,Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'prospect'))
import pv_counts as pv

def project(job):
    meta,_,post=job
    path=post.replace(':post.json','.json')
    for retry in range(5):
        try:
            if not getattr(pv.local,'c',None):
                pv.local.c=http.client.HTTPSConnection('raw.githubusercontent.com',timeout=25)
            pv.local.c.request('GET','/'+pv.UPSTREAM+'/'+pv.REV+'/'+path)
            response=pv.local.c.getresponse()
            data=json.loads(response.read())
            if response.status!=200: raise ValueError()
            if isinstance(data,dict):data=[data]
            patches=[x['patch'] for x in data if x.get('patch')]
            # Do not resolve ambiguity with an outcome.
            atoms=set()
            if len(set(patches))==1:
                for line in patches[0].splitlines():
                    if line[:1] not in ('+','-') or line.startswith(('+++','---')):continue
                    w=re.findall(r'[\w.]+|==|!=|>=|<=|<|>',line[1:])[:100]
                    for size in (1,2):
                        atoms.update(pv.key(meta[1]+str([line[0],w[i:i+size]]))
                                     for i in range(len(w)-size+1))
            return [meta[2],meta[1],pv.key(path.split(':')[-2]),len(set(patches)),sorted(atoms)]
        except Exception:
            if getattr(pv.local,'c',None):pv.local.c.close()
            pv.local.c=None
            time.sleep(2**retry)
    raise RuntimeError(meta[2])

def main(folder):
    folder=Path(folder)
    rev,files=json.loads((folder/'pv_index.json').read_bytes())
    assert rev==pv.REV
    cache=folder/'cooccur25.jsonl'
    done={json.loads(x)[0] for x in cache.read_text().splitlines()} if cache.exists() else set()
    with cf.ThreadPoolExecutor(8) as pool,cache.open('a') as f:
        for i,row in enumerate(pool.map(project,[job for job in pv.records(files) if job[0][2] not in done])):
            print(json.dumps(row),file=f,flush=True)
            if i%200==0:print(i,flush=True)
    rows=sorted(map(json.loads,cache.read_text().splitlines()))
    print(Counter(r[3] for r in rows))
    assert len(rows)==len(set(r[0] for r in rows))==1324
    ids=defaultdict(dict)
    out={}
    for key,task,model,n,atoms in rows:
        out[key]=[model,n,[ids[task].setdefault(x,len(ids[task])) for x in atoms]]
    Path(__file__).with_name('support.json').write_bytes(json.dumps(out,separators=(',',':')).encode())

if __name__=='__main__':main(sys.argv[1])
