"""Offline replay of numerical decisions. Does not execute third-party repair code."""
from base import *
import subprocess as sp,os
def replay():
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    entries=['audit','test_dispatch','ranking','report','contrast','screen','extent','withdraw',
             'lazy','helpers','calibrate','duel','prune','family','transfer_eval']
    def fingerprints():
        return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in D.iterdir() if p.suffix in ('.gz','.csv') and p.name!='longtail.gz'}
    before=fingerprints()
    for name in entries:
        print('Checking',name,flush=True)
        sp.run([sys.executable,'-B',str(D/(name+'.py'))],check=True,env=env)
    assert fingerprints()==before
    assert len(table('longtail_lock.csv.gz'))==1182 and len(table('queue.csv.gz'))==7679
    assert len(load('public.gz'))==len(load('hidden.gz'))==116
    print('OK',len(before),'unchanged files')
if __name__=='__main__':replay()
