"""New executions. Order before testing, stop in the container on first stable pass."""
from live import *
sys.path.insert(0,str(D.parent/'recheck'))
from select25 import scores

def order_panels():
    f=read('features')
    for t,p in panels():
        score=scores([[None,q['valid'],f[t].get(q['h'],[])] for q in p])
        yield t,[p[j] for j in sorted(score,key=lambda j:-round(score[j]['ptv'],12))]

def main(local,cache):
    cache.mkdir(exist_ok=True,parents=True)
    import inspect
    worker=cache/'worker26.py'
    src=(W/'worker.py').read_text(encoding='utf8')
    src=src.replace('def run():',inspect.getsource(state)+'\ndef run():')
    anchor='        print(json.dumps([key,res]),flush=True)'
    assert src.count(anchor)==1
    src=src.replace(anchor,anchor+"""
        if key!='base' and isinstance(res,list) and res and isinstance(res[0],list):
            n=len(res[0])
            if n and state(res,n)=='P'*n:break
""")
    worker.write_bytes(src.encode())
    start=time.perf_counter()
    jobs=list(order_panels())
    with cf.ThreadPoolExecutor(4) as executor:
        futures=[executor.submit(launch,a,local,cache,worker) for a in jobs]
        for f in futures:f.result()
    elapsed=time.perf_counter()-start
    print('wall seconds',elapsed)
    data=[json.loads((cache/(t+'.json')).read_bytes()) for t,_ in jobs if amplify(t)[0]]
    (D/'online.json').write_bytes(json.dumps(dict(wall=elapsed,runs=data),sort_keys=True).encode())

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
