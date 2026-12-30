"""Acquire pinned public SWE-rebench archives. No scoring or trajectory decoding."""
import concurrent.futures as cf, time, urllib.request as u, json
from pathlib import Path as P
def fetch(pair):
    url,f=pair
    target=P('raw')/f
    if target.exists():return
    for i in range(4):
        try:
            with u.urlopen(url+('?download=true' if i%2 else ''),timeout=95) as r:
                data=r.read()
            assert data[:4]==data[-4:]==b'PAR1'
            target.write_bytes(data)
            print(f,len(data),flush=True)
            return
        except Exception as e: print(f,type(e).__name__,str(e)[:80],flush=True);time.sleep(2+i)
    raise ValueError(f)
if __name__=='__main__':
    P('raw').mkdir(exist_ok=True)
    todo=[]
    for suffix,rev in [('-trajectories','ed7fa382d5a6bbdd1524a0fde184f76fc88982e8'),('','34d5a58864acf91613740a09ec5d205228dcfa39')]:
        meta=P('meta'+suffix+'.json')
        if not meta.exists():meta.write_bytes(u.urlopen('https://huggingface.co/api/datasets/nebius/SWE-rebench-leaderboard'+suffix+'/revision/'+rev).read())
        d=json.loads(meta.read_bytes())
        assert d['sha']==rev
        for r in d['siblings']:
            f=r['rfilename']
            if f.endswith('.parquet') and ('python_spring' in f or 'multilingual_2026' in f or '2026_' in f or 'test-' in f):
                todo.append((f'https://huggingface.co/datasets/nebius/SWE-rebench-leaderboard{suffix}/resolve/{rev}/{f}',f.split('/')[-1]))
    with cf.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,todo))
