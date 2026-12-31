"""Fetch published validation booleans separately from anonymised edit incidences."""
import sys,json,csv,concurrent.futures as cf,hashlib
from collections import Counter,defaultdict
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'recheck'))
from project_security import project,pv
from stats24 import write

def items(index):
    rev,files=json.loads(index.read_bytes())
    assert rev==pv.REV
    seen={x['project'] for x in csv.DictReader(open(D.parent/'prospect/security.csv'))}
    for path,_ in sorted(files):
        if not path.endswith(':post.json'):continue
        agent,tag=path.split('/')[-2:]
        case,model,i,_=tag.split(':')
        r=pv.key(case.split('-')[0])
        if r not in seen:
            key=pv.key('artifacts/eval/gentest/'+case+'/'+agent+':'+model+':'+i+':gen1.json')
            yield [r,pv.key(case),key,agent],[],path

def main(index,folder,phase):
    assert phase in ['inputs','grade']
    cases=list(items(Path(index)))
    assert len(cases)==len({x[0][2] for x in cases})==1553
    if phase=='grade':
        assert hashlib.sha256((D/'queue.csv').read_bytes()).hexdigest()==(D/'lock.txt').read_text().strip()
    folder=Path(folder)
    folder.mkdir(exist_ok=True)
    path=folder/(phase+'.jsonl')
    cache=dict(map(json.loads,path.read_text().splitlines())) if path.exists() else {}
    def get(job):
        meta,_,post=job
        try:
            value=project(job)[2:] if phase=='inputs' else pv.boolean(post)
            return meta[2],value
        except Exception:return meta[2],None
    with path.open('a') as f,cf.ThreadPoolExecutor(10) as pool:
        for i,(key,v) in enumerate(pool.map(get,[j for j in cases if j[0][2] not in cache])):
            if v is not None:
                print(json.dumps([key,v]),file=f,flush=True)
                cache[key]=v
            if i%250==0:print(i,len(cache),flush=True)
    assert len(cache)==1553,len(cache)
    if phase=='grade':
        write(D/'post.csv',[dict(id=k,post=v) for k,v in sorted(cache.items())])
    else:
        data=[]
        ids=defaultdict(dict)
        for (repo,t,key,agent),_,_ in sorted(cases):
            model,n,atoms=cache[key]
            data.append([repo,t,key,agent,model,n,[ids[t].setdefault(x,len(ids[t])) for x in atoms]])
        print(Counter(a[5] for a in data))
        (D/'inputs.json').write_bytes(json.dumps(data,separators=(',',':')).encode())

if __name__=='__main__':main(*sys.argv[1:])
