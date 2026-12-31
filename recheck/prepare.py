"""Offline projection from R24 preprocessing cache and pinned archives."""
import sys,gzip,tarfile,json,re,hashlib
from collections import defaultdict,Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'prospect'))
from ingest import old_keys,sha,jobs
from canonical import canonical
from broker import RESULT
from timing import signature

def cohort(folder):
    avoid=old_keys()
    prior={}
    for g in sorted((D.parent/'prospect/inputs').glob('*.gz')):
        for sp,r,t,z in map(json.loads,gzip.open(g)):
            avoid.add(canonical(r,t)[0])
            if sp=='external':prior.update({x[0]:x[3][18] for x in z})
    tails={r.split('/')[-1] for r in avoid}
    rows=defaultdict(lambda:defaultdict(list))
    for g in sorted(folder.glob('*-0*.gz')):
        for sp,r,t,b,src,k,ix,ok,e,x in map(json.loads,gzip.open(g)):
            if sp!='external':continue
            repo,num=canonical(r,t)
            if repo.split('/')[-1] not in tails:
                rows['/' not in r,t,b,repo,num][src].append([ix,k,ok,e,x[18]])
    tasks=[]
    seen=set()
    for (_,t,b,r,num),v in sorted(rows.items()):
        if (r,num) in seen or min(len(v[a]) for a in ['combo2','iter2'])<4:continue
        seen.add((r,num))
        ids={}
        pool=[]
        for tag in ['combo2','iter2']:
            for _,k,ok,e,tok in sorted(v[tag])[:8]:
                pool.append([k,int(tag=='combo2'),ok,[ids.setdefault(a,len(ids)) for a in e],tok])
        tasks.append([r,t,pool])
    print(len(tasks),len({r for r,t,z in tasks}),flush=True)
    return tasks,prior

def scan(arg):
    path,keys=arg
    out={}
    with tarfile.open(path,'r|gz') as a:
        for m in a:
            k=sha(m.name[:-5])
            if k not in keys:continue
            j=json.load(a.extractfile(m))
            inst=j['instance']
            f=set(signature(inst.get('FAIL_TO_PASS')))
            p=set(signature(inst.get('PASS_TO_PASS')))-f
            changed=set(re.findall(r'^(?:--- a/|\+\+\+ b/)([^\t\n]+)',inst.get('test_patch') or '',re.M))
            before=inst.get('PASS_TO_PASS') or []
            if isinstance(before,str):
                try:before=json.loads(before)
                except ValueError:before=[]
            clean={sha(x)[:20] for x in before if isinstance(x,str) and x.split('::')[0] not in changed}&p
            size=j['all_tokens_length']
            assert size==keys[k] and size==len(j['prompt_token_ids'])+len(j['response_token_ids'])
            out[k]=[sorted(f),sorted(p),sorted(clean),int(sum(j['loss_mask']))]
    return out

def project(folder,keys,grade):
    data={}
    for tag in ['combo2','iter2']:
        with tarfile.open(folder/tag/'rewards.tar.gz','r|gz') as z:
            for m in z:
                if not m.name.endswith('_rewards.json'):continue
                k=sha(m.name[:-len('_rewards.json')])
                if k not in keys:continue
                f,p,c,mask=keys[k]
                j=json.load(z.extractfile(m))
                seen={}
                for status,test in RESULT.findall(j.get('output') or ''):
                    h=sha(test.strip())[:20]
                    seen[h]=min(seen.get(h,1),int(status=='PASSED'))
                def verdict(s):
                    if any(seen.get(h)==0 for h in s):return -1
                    return int(bool(s) and all(seen.get(h)==1 for h in s))
                if grade:data[k]=[int(j['resolved']),verdict(f),round(j.get('reward_eval_time') or 0,3)]
                else:data[k]=[verdict(p),verdict(c)]
    return data

def save(file,rows):
    with (D/file).open('wb') as b,gzip.GzipFile(filename='',mode='wb',fileobj=b,mtime=0) as f:
        for row in rows:f.write((json.dumps(row,separators=(',',':'))+'\n').encode())

def run(folder,mode):
    tasks,prior=cohort(folder)
    cache=folder/'views25.json'
    if mode=='scan':
        keys={k:l for r,t,z in tasks for k,_,_,_,l in z}
        assert keys.keys().isdisjoint(prior)
        keys.update(prior)
        views={}
        with ProcessPoolExecutor(4) as ex:
            for part in ex.map(scan,[(a,keys) for a,*_ in jobs(folder)]):
                views.update(part)
                print(len(views),flush=True)
        assert views.keys()==keys.keys()
        cache.write_text(json.dumps(views))
    views=json.loads(cache.read_bytes())
    if mode=='grade':
        assert sha((D/'predictions.csv').read_text())==(D/'lock.txt').read_text().strip()
        outcomes=project(folder,{k:v for k,v in views.items() if k not in prior},True)
        save('labels.gz',[[t,[outcomes.get(x[0],[0,0,0]) for x in z]] for _,t,z in tasks])
        return
    checks=project(folder,views,False)
    def extras(k):
        f,p,c,mask=views[k]
        return [*checks.get(k,[0,0]),mask,len(p),len(c)]
    save('fresh.gz',[[r,t,[[*x[1:],*extras(x[0])] for x in z]] for r,t,z in tasks])
    save('prior.gz',[[k,*extras(k)] for k in sorted(prior)])

if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
