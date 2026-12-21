"""Recompute headline results offline using only committed CSV files and the Python standard library."""
import csv,statistics,collections,json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
D=root/'results'
def rows(name):
 with (D/(name+'.csv')).open(encoding='utf8') as f:return list(csv.DictReader(f))
def main():
 for k,v in json.loads((D/'locked.json').read_text()).items():
  if k.startswith('patch-evidence/'):
   assert hashlib.sha256((root/k.split('/',1)[1]).read_bytes()).hexdigest()==v,k
 tasks=rows('tasks');pairs=rows('pairs');cs=rows('candidates');scores=rows('scores')
 outcomes={(r['task'],int(r['index'])):int(r['resolved']) for r in cs}
 assert len(outcomes)==len(cs)==1995 and len(pairs)==10991
 assert sum(r['yA']!=r['yB'] for r in pairs)==2325
 for r in pairs:
  for key,side in [('left','yA'),('right','yB')]:assert outcomes[r['task'],int(r[key])]==int(r[side])
 for summary in scores:
  mode=summary['method'];scope=summary['scope']
  records=[r for r in tasks if r['policy']==mode and r['scope']==scope]
  assert len(records)==len(set(q['task'] for q in records))==191
  if scope=='pairs':
   groups=collections.defaultdict(list)
   for p in pairs:
    pick=int(p[mode]) or (0 if mode=='uniform' else int(p['prior']))
    a,b=int(p['yA']),int(p['yB'])
    groups[p['task']].append(a if pick==1 else b if pick==-1 else (a+b)/2)
  for t in records:
   i=t['task']
   vals=groups[i] if scope=='pairs' else [outcomes[i,int(k)] for k in t['selected'].split()]
   assert abs(statistics.mean(vals)-float(t['score']))<1e-10
  avg=statistics.mean(float(r['score']) for r in records)
  ref=statistics.mean(float(r['base']) for r in records)
  for k,v in [('score',avg),('base',ref),('pp',avg-ref)]:assert abs(100*v-float(summary[k]))<0.000051
  if mode in ('evidence','prior','uniform','route','strict'):
   print(f'{scope:6s} {mode:10s} {100*avg:8.4f}% {100*(avg-ref):+8.4f} pp')
 print('Verified all',len(scores),'rows, 191 tasks, 1,995 candidates and 10,991 pairs.')
if __name__=='__main__':main()
