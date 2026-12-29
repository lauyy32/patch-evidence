"""Post-reveal mechanism checks and subgroup descriptions. No changes to predictions."""
from grade import *
def extra():
 reg,data,arms=load()
 out=[]
 for sel in ['all','no-redis','deepswe','swebench-pro','swe_bench_multilingual']:
  d={k:v for k,v in data.items() if sel=='all' or (sel=='no-redis' and reg[k]['repo']!='redis/redis') or reg[k]['source']==sel}
  for a in arms:out.append(dict(sample=sel,arm=a,**aggregate([metric(b,a) for b in d.values()])))
 write('subgroups.csv',out)
 pairs=[('select','loose'),('freq','gold'),('select','vote'),('joint','freq')]
 write('posthoc.csv',[paired(data,reg,data,m,b) for m,b in pairs])
 # Candidate-level failures distinguish unsupported optional arguments from the sole confirmed conflict.
 cnt=Counter()
 for k,b in data.items():
  for u,y,p,c,a,bad,ok in b:
   if bad:cnt[(k,y)]+=1
 print('binding conflicts by benchmark pass',sorted(cnt.items()))
 if P('calls.csv').exists():
  wr=read('calls.csv');write('failures.csv',[r for r in wr if r['result']=='fail'])
  print('per call',Counter(a['result'] for a in wr))
  assert Counter((k,u) for k,v in data.items() for u,y,p,c,a,bad,ok in v for _ in range(bad))==Counter((r['key'],r['uid']) for r in wr if r['result']=='fail')
 for k in ['blind','full','select','joint','freq']:
  print(k,Counter((r[1],int(r[2][k]>=.5)) for b in data.values() for r in b if r[5]))
if __name__=='__main__':extra()
