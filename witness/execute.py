"""Host orchestrator, no imports of repo or candidate code on the host."""
from sources import *
import ast,subprocess,os
def cases(k):
    tree=ast.parse(P('cards',k+'.py').read_bytes())
    return ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and n.targets[0].id=='CASES'))
def launch(k,keys,folder,image):
    z=P(folder,k+'.json')
    if z.exists():
        if set(load(z))==set(keys):return
        raise ValueError('different key set '+k)
    assert re.fullmatch(r'[\w.-]+',k)
    patches={h:'' if h=='base' else P('diffs',h).read_text(encoding='utf8') for h in keys}
    cmd=['docker','run','--rm','-i','--network','none','--read-only','--user','65534:65534',
         '--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','64','--memory','1152m','--cpus','1.25',
         '--tmpfs','/tmp:rw,nosuid,nodev,size=450m,mode=1777',
         '-e','PYTHONHASHSEED=12','-e','PYTHONDONTWRITEBYTECODE=1','-e','HOME=/tmp','-e','OPENBLAS_NUM_THREADS=1','-e','OMP_NUM_THREADS=1',
         '-v',str(P('src',k+'.tgz').resolve())+':/input.tgz:ro','-v',str(P('worker.py').resolve())+':/worker.py:ro',
         image,'python','-B','/worker.py']
    res=subprocess.run(cmd,input=json.dumps(dict(card=P('cards',k+'.py').read_text(encoding='utf8'),patches=patches)).encode(),capture_output=True)
    if res.returncode:
        print('INFRA',k,res.stderr[-300:],flush=True);return
    data=dict(json.loads(line) for line in res.stdout.splitlines())
    assert set(data)==set(keys)
    dump(z,data)
    print(k,len(keys),flush=True)
def valid(v):
    return isinstance(v,list) and len(v)==2 and all(isinstance(a,list) for a in v) and len(v[0])==len(v[1])
def stable(v):
    # Looking up a cached exported symbol need not execute a Python function.
    # Require actual repository code in each process, not in each lookup.
    if not valid(v):return []
    local=all(any(a[4]>0 for a in order) for order in v)
    return [a[0] if local and a[:3]==b[:3] else '?' for a,b in zip(*v)]
def qualify(k):
    f=P('base',k+'.json')
    return f.exists() and 'F' in stable(load(f)['base'])
def run(mode,image):
    pools=load('pools.json')
    d=load('cohort.json')
    folder=mode
    P(folder).mkdir(exist_ok=True)
    if mode not in ['base','dev','stage']:
        for p,h in load('design.lock').items():assert sha(P(p).read_bytes())==h,p
        if mode=='target':
            for p,h in load('plan.lock').items():assert sha(P(p).read_bytes())==h,p
        for k,v in load('base19.json').items():
            if cases(k):assert stable(load(P('base',k+'.json'))['base'])==v,k
    jobs=[]
    chunks={}
    for k,g in pools.items():
        if not P('cards',k+'.py').exists() or not cases(k):continue
        if mode in ('base','stage'):keys=['base']
        elif not qualify(k):continue
        elif mode=='dev':
            if d[k]['split']!='dev':continue
            keys=list(dict.fromkeys(t['h'] for v in g['target'].values() for t in v))
        elif d[k]['split']!='test':continue
        elif mode=='shadow':keys=list(dict.fromkeys(t['h'] for t in g['shadow']))
        elif mode=='target':
            keys=list(dict.fromkeys(t['h'] for v in g['target'].values() for t in v))
        else:raise ValueError(mode)
        if mode=='target' and len(keys)>16:
            chunks[k]=[]
            for n in range(0,len(keys),15):
                sub=P(folder,str(n))
                sub.mkdir(exist_ok=True)
                chunks[k].append(sub/(k+'.json'))
                jobs.append((k,keys[n:n+15],sub,image))
        elif keys:jobs.append((k,keys,folder,image))
    jobs.sort(key=lambda a:not a[0].startswith(('graphistry','sqlfluff','oemof','zarr','microsoft','zauberzeug','deltares','schemathesis','spack','meltano','apache')))
    with cf.ThreadPoolExecutor(6) as p:list(p.map(lambda a:launch(*a),jobs))
    for k,parts in chunks.items():
        if all(path.exists() for path in parts):
            dump(P(folder,k+'.json'),{a:b for path in parts for a,b in load(path).items()})
if __name__=='__main__':run(*sys.argv[1:])
