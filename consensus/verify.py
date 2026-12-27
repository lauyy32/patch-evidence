"""Offline audit from per-item equivalence classes, without third-party test payloads."""
import base64,gzip,os,tempfile
from lib import *
from tables import analyze
from audit16 import audit
from survey import roll
root=Path(__file__).resolve().parent
def run():
 if not __debug__:raise RuntimeError('Enable assertions')
 for lock in ('pilot','stress','outcomes'):
  for name,h in read(root/(lock+'.lock')).items():
   if (root/name).exists():assert sha(root/name)==h,name
 with tempfile.TemporaryDirectory() as folder:
  here=Path.cwd()
  try:
   os.chdir(folder)
   for file,lock in [('matrix.csv','stress'),('judgments.csv','outcomes')]:
    data=gzip.decompress(base64.b64decode((root/(file+'.gz.b64')).read_bytes()))
    Path(file).write_bytes(data)
    assert sha(file)==read(root/(lock+'.lock'))[file]
   m=rows('matrix.csv');events=rows('judgments.csv')
   for d,ns in refs.items():
    block=[r for r in m if r['domain']==d]
    for i,n in enumerate(ns):
     stat=next(s for s in rows(root/'strength.csv') if s['engine']==n)
     assert len(block)==int(stat['n'])
     assert sum(r['answers'][i]=='T' for r in block)==int(stat['hit'])
     assert sum(r['answers'][i]=='?' for r in block)==int(stat['unknown'])
   roll()
   for p,data in {**analyze(m,events),**audit(m,events)}.items():write(p,data)
   for p in Path('.').glob('*.csv'):
    if p.name not in ['matrix.csv','judgments.csv']:assert p.read_bytes()==(root/p.name).read_bytes(),p
   print('phase qualified same      arm before after corrected filled lost')
   for ph in 'OAB':
    def sub(p):return [r for r in rows(p+'.csv') if r['phase']==ph and float(r['min_train'])==.9]
    def sums(rs,fields):return [sum(int(r[k]) for r in rs) for k in fields.split()]
    for name in ('top','vote','py/'):
     arms=[r for r in sub('effects') if r['arm'].startswith(name)]
     print(ph,*sums(sub('transfer'),'n same'),name,*sums(arms,'before after corrected filled lost'))
   print('OK',len(m),len(events))
  finally:os.chdir(here)
if __name__=='__main__':run()
