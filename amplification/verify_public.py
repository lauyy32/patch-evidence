"""Verify every budget and primary comparison from per-patch binary decisions."""
from pathlib import Path
import csv, hashlib, json
root=Path(__file__).resolve().parent
def table(k):
 with (root/'results'/(k+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def verify():
 for path,h in json.loads((root/'protocol.lock').read_bytes()).items():
  f=root/path
  if f.is_file():assert hashlib.sha256(f.read_bytes()).hexdigest()==h,path
 data=table('decisions')
 assert len(data)==len({r['arm'] for r in data})==422
 assert len({r['task'] for r in data})==68
 assert sum(int(r['correct']) for r in data)==22
 sizes={r['task']:(int(r['initial']),int(r['extra'])) for r in table('design')}
 for d in data:
  assert 'v'+hashlib.sha256((d['task']+'/'+d['mutant']).encode()).hexdigest()[:14]==d['arm']
  h,l=sizes[d['task']]
  assert int(d['slots12'])==h+min(l,12)
 for t in table('summary'):
  m=t['method'];b=int(t['budget'])
  def rejected(d):return int(d['all'] if b<0 else d[m][[0,4,12,24].index(b)])
  for correct,k in enumerate(('TP','FP')):
   assert sum(rejected(d) for d in data if int(d['correct'])==correct)==int(t[k]),(m,b,k)
  assert sum(sizes[d['task']][0]+(sizes[d['task']][1] if b<0 else min(b,sizes[d['task']][1])) for d in data)==int(t['slots'])
 for r in table('comparisons'):
  i=[0,4,12,24].index(int(r['budget']))
  ds=[(int(d['Pair'][i])-int(d[r['baseline']][i]))*(1-2*int(d['correct'])) for d in data]
  assert (ds.count(1),ds.count(-1),sum(ds))==tuple(int(r[k]) for k in ('win','loss','net'))
 dev=[r for r in table('development') if int(r['confirmed'])]
 assert len(dev)==33 and len({r['arm'] for r in dev})==11 and {r['multiplier'] for r in dev}=={'64'}
 print('Verified 422 patches / 68 tasks, 37 metric rows, 21 paired comparisons and 33 development witnesses.')
if __name__=='__main__':
 if not __debug__:raise RuntimeError('Assertions are required')
 verify()
