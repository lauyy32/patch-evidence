"""Post-score projection. Does not change orders, predictions or archival labels."""
from score import *
def main():
 for stage in ['protocol','prediction','confirmation']:check(stage)
 signals={x['arm']:x for x in rows(O/'signals.csv')}
 orders=read(O/'orders.json');data={};proof={};causes=[];raw=[]
 for r in rows(O/'verdicts.csv'):
  a=r['arm'];t=r['task'];key=(r['method'],int(r['n']))
  group=data.setdefault(a,{})
  assert key not in group
  group[key]=r
  if r['reason']:
   s=(t,a,r['seed'],r['mode'],r['reason'],r['repeat'])
   proof.setdefault(s,len(proof)+1)
 for a,group in data.items():
  r=group['Guide',12];t=r['task'];s=signals[a];head=int(s['head'])
  out={k:r[k] for k in ['task','arm','mutant','correct']}
  out['changed12']=int(set(map(tuple,orders[a]['Guide'][:head+12]))!=set(map(tuple,orders[a]['Off'][:head+12])))
  ids=[]
  for name in methods+['FullDiff','FullRule']:
   g=[group[name,n] for n in ([-1] if name.startswith('Full') else budgets)]
   out[name]=''.join(v['reject'] for v in g)
   for v in g:
    i=proof.get((t,a,v['seed'],v['mode'],v['reason'],v['repeat']),0)
    assert bool(i)==bool(int(v['reject']))
    ids.append(str(i) if i else '')
  out['proof_ids']='.'.join(ids)
  raw.append(out)
 write(O/'decisions.csv',raw)
 write(O/'witnesses.csv',[dict(id=i,task=t,arm=a,seed=u,mode=m,reason=y,repeat=z) for (t,a,u,m,y,z),i in proof.items()])
 print(len(raw),'candidates',len(proof),'distinct proofs')
 for stage in ['control','blind','confirm']:
  cnt=collections.Counter()
  for d in read(O/(stage+'-qc.json')).values():cnt.update(d)
  print(stage,cnt)
if __name__=='__main__':main()
