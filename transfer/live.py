"""Regenerate ordinary issue probes and execute on the pre-fix tree only."""
from pathlib import Path
import ast,json,hashlib,sys,re,subprocess,time,concurrent.futures as cf
D=Path(__file__).resolve().parent
W=D.parent/'witness'
def read(name):return json.loads((W/(name+'.json')).read_bytes())
def digest(x):return hashlib.sha256(x.encode()).hexdigest()

def amplify(t):
    text=(W/'cards'/(t+'.py')).read_text(encoding='utf8')
    cases=ast.literal_eval(next(a.value for a in ast.parse(text).body if isinstance(a,ast.Assign) and a.targets[0].id=='CASES'))
    if not cases:return '',0,0
    key=t.rsplit('-',1)[-1].split('_')[0]
    # Exhaust small bounded domains or synthesize fresh values within each API contract.
    extra={
     '662':[([j,j+2,j+5,j+8],j%4) for j in range(4)],
     '1121':[(j,) for j in [0,4,8]],
     '2338':[(s,n) for s in ('+05:30','-02:00') for n in (0,61,3599)],
     '1117':[(n,i) for n in (2,5,8) for i in range(3)],
     '4056':[(a,b,c) for a,b,c in [(1,1,2),(3,2,None),(4,0,8),(0,7,7)]],
     '625':[(q,'z','elem') for q in ['title','quantity','v_26']],
     '8039':[('round26_field_'+str(j),) for j in range(3)],
     '921':[(t0,off) for t0 in (38,42) for off in (4,5)],
     '776':[(n,b) for n in [2,3,4] for b in [True,False]],
     '3239':[(a,b,n,a if n else b) for a in [False,True] for b in [False,True] for n in range(4)],
     '2491':[('round_field_'+str(i),'renamed_field_'+str(i),'keep this note') for i in range(3)],
     '1106':[(x,y) for x in range(4) for y in range(x+1)],
     '3660':[(x,i) for x in (0,8.5,'probe26') for i in (1,2)],
     '7615':[(a,b,c) for a in ['r26'] for b in ['status_key','local_id'] for c in [' :: text','::int','']],
     '7187':[('score26',k,frame) for k in ['time_id','time_id desc'] for frame in ['', 'rows between 2 preceding and current row']],
     '7457':[('sales26','qty','day',n) for n in (2,5,14)],
     '7479':[(f'AI.EMBED("sample{j}")',) for j in range(3)],
     '716':[(a,'name',v) for a in ['object','literal'] for v in ['abc_26','0009','round26']],
     '5858':[('data',s) for s in ['26','hello world','a b c']]
    }.get(key,[])
    added=[v for v in extra if v not in cases]
    return text+'\nCASES += '+repr(added)+'\n',len(cases),len(added)

def panels():
    pools=read('pools')
    for t,meta in sorted(read('cohort').items()):
        if meta['split']!='test':continue
        systems=pools[t]['target']
        # Round-robin, first submitted slot from up to eight distinct systems.
        picks=[v[0] for s,v in sorted(systems.items(),key=lambda e:digest(t+'|'+e[0])) if v][:8]
        yield t,picks

def state(v,n):
    if not isinstance(v,list) or len(v)!=2 or not all(isinstance(a,list) and len(a)==n for a in v):
        return '?'*n
    if not all(any(x[4] for x in a) for a in v):return '?'*n
    return ''.join(x[0] if x[:3]==y[:3] else '?' for x,y in zip(*v))

def launch(task,local,cache,worker=None):
    t,picks=task
    assert re.fullmatch(r'[\w.-]+',t)
    card,n,m=amplify(t)
    result=cache/(t+'.json')
    if not card or result.exists():return
    keys=['base']+list(dict.fromkeys(a['h'] for a in picks if a['valid']))
    assert all(re.fullmatch('[0-9a-f]{64}',h) for h in keys[1:])
    patches={h:'' if h=='base' else (local/'diffs'/h).read_text(encoding='utf8') for h in keys}
    src=local/'src'/(t+'.tgz')
    assert src.is_file()
    cmd=['docker','run','--rm','-i','--pull=never','--network','none','--read-only','--user','65534:65534',
         '--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','64','--memory','1152m','--cpus','1.25',
         '--tmpfs','/tmp:rw,nosuid,nodev,size=450m,mode=1777',
         '-e','PYTHONHASHSEED=12','-e','PYTHONDONTWRITEBYTECODE=1','-e','HOME=/tmp','-e','OPENBLAS_NUM_THREADS=1','-e','OMP_NUM_THREADS=1',
         '-v',str(src.resolve())+':/input.tgz:ro','-v',str(worker or W/'worker.py')+':/worker.py:ro',
         'patch-evidence19:final','python','-B','/worker.py']
    start=time.perf_counter()
    res=subprocess.run(cmd,input=json.dumps(dict(card=card,patches=patches)).encode(),capture_output=True,timeout=350)
    if res.returncode:raise RuntimeError(t,res.stderr[-240:])
    observations=dict(json.loads(s) for s in res.stdout.splitlines())
    if worker:
        assert list(observations)==keys[:len(observations)]
        assert len(observations)==len(keys) or state(observations[keys[len(observations)-1]],n+m)=='P'*(n+m)
    else:assert set(observations)==set(keys)
    row=dict(task=t,n=n,new=m,sec=round(time.perf_counter()-start,4),hash=digest(card),
             observations={h:state(v,n+m) for h,v in observations.items()})
    result.write_bytes(json.dumps(row).encode())
    print(t,len(observations),row['sec'],flush=True)

if __name__=='__main__':
    local,cache=map(Path,sys.argv[1:])
    cache.mkdir(exist_ok=True,parents=True)
    jobs=list(panels())
    start=time.perf_counter()
    with cf.ThreadPoolExecutor(4) as executor:
        futures=[executor.submit(launch,a,local,cache) for a in jobs]
        for f in futures:f.result()
    print('wall seconds',time.perf_counter()-start)
    data=[json.loads((cache/(t+'.json')).read_bytes()) for t,_ in jobs if amplify(t)[0]]
    (D/'live.json').write_bytes(json.dumps(data,sort_keys=True).encode())
