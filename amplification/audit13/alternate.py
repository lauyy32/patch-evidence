"""Repeat the changed batches on the regenerated input panel, never overwrite either full run."""
from cold import *
import shutil
if __name__=='__main__':
 alt=HERE/'alternate';a=alt/'archive';w=alt/'data'
 a.mkdir(parents=True,exist_ok=True);w.mkdir(parents=True,exist_ok=True)
 for p in CW.glob('*'):shutil.copy2(p,w/p.name)
 shutil.copy2(CW/'rebuilt-bank.json',w/'bank.json')
 x=read(W/'bank.json');y=read(w/'bank.json')
 changed={t for t in x if x[t]!=y[t]}
 tasks=read(w/'batches.json')
 ids=[i for i,g in enumerate(tasks) if changed.intersection(g)]
 print(changed,ids,flush=True)
 for i in ids:shutil.copy2(CA/f'bin{i}.tar.gz',a/f'bin{i}.tar.gz')
 run.A=a;run.W=w
 with cf.ThreadPoolExecutor(2) as pool:list(pool.map(lambda i:run.run(i,'blind'),ids))
