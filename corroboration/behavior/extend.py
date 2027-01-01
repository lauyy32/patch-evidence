"""Apply the same paired source cards to the entire single-system archive."""
from launch import D,live,Path,FunctionType,sys,subprocess,json,IMAGE,fresh,cf,time

def targets():
    # Re-use all panel observations, including the base run.
    # Re-measure the original Flash positions when they were not in the panel,
    # to preserve the same setup with two arms in one child.
    done=json.loads((D/'supplement.json').read_bytes())['runs']
    pools=live.read('pools')
    for row in sorted(done,key=lambda r:-r['sec']):
        t=row['task']
        qs=[q for v in pools[t]['target'].values() for q in v if q['h'] not in row['observations']]
        yield t,qs

def execute(local,cache):
    cache.mkdir(parents=True,exist_ok=True)
    assert subprocess.check_output(['docker','image','inspect','patch-evidence19:final','--format','{{.Id}}']).decode().strip()==IMAGE
    run=FunctionType(live.launch.__code__,dict(vars(live),amplify=fresh),argdefs=(None,))
    jobs=list(targets())
    start=time.perf_counter()
    with cf.ThreadPoolExecutor(5) as ex:
        batch=[ex.submit(run,j,local,cache) for j in jobs]
        for f in cf.as_completed(batch):f.result()
    elapsed=time.perf_counter()-start
    results=[json.loads((cache/(t+'.json')).read_bytes()) for t,_ in jobs]
    with (cache/'expanded.json').open('x',encoding='utf8') as f:
        json.dump(dict(wall=elapsed,runs=results,image=IMAGE),f,sort_keys=True)
    print('tasks',len(jobs),'wall',elapsed)

def retry(t,local,cache):
    """Restart one wall-time-limited job in smaller containers. Keep the base in both."""
    assert subprocess.check_output(['docker','image','inspect','patch-evidence19:final','--format','{{.Id}}']).decode().strip()==IMAGE
    run=FunctionType(live.launch.__code__,dict(vars(live),amplify=fresh),argdefs=(None,))
    qs=list({q['h']:q for q in dict(targets())[t]}.values())
    dest=cache/(t+'.json')
    assert not dest.exists()
    parts=[]
    for j in range(0,len(qs),24):
        p=cache/('part-'+str(j))
        p.mkdir(exist_ok=True,parents=True)
        run((t,qs[j:j+24]),local,p)
        parts.append(json.loads((p/dest.name).read_bytes()))
    out=parts[0].copy()
    assert len({q['observations']['base'] for q in parts})==1
    out.update(observations={h:v for q in parts for h,v in q['observations'].items()},
               sec=round(sum(q['sec'] for q in parts),4), parts=len(parts))
    with dest.open('x',encoding='utf8') as f:json.dump(out,f)

def collect(cache,failed_task):
    """Index all completed task files after one task hit live.launch's 350s timeout."""
    paths=[cache/(t+'.json') for t,_ in targets()]
    rows=[json.loads(p.read_bytes()) for p in paths]
    assert [r['task'] for r in rows if r.get('parts',1)>1]==[failed_task]
    # On the Windows experiment host, ctime is cache directory creation time.
    wall=max(p.stat().st_mtime for p in paths)-cache.stat().st_ctime
    with (cache/'expanded.json').open('x',encoding='utf8') as f:
        json.dump(dict(wall=round(wall,4),runs=rows,image=IMAGE,
                       timeouts=[dict(task=failed_task,limit=350)]),f,sort_keys=True)

if __name__ == '__main__':
    if sys.argv[1]=='collect':collect(Path(sys.argv[2]),sys.argv[3])
    elif len(sys.argv)==4:retry(sys.argv[3],*map(Path,sys.argv[1:3]))
    else:execute(*map(Path,sys.argv[1:]))
