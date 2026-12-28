"""Trace a planned call or source observation to its donor group and evaluation diff."""
import sys
from observe import *
from bindcheck import signatures
def audit():
 table=[]
 for r in cohort('test'):
  key=r['key'];d=P('test');plan=load(d/'plans'/key)
  if not plan['binding']:continue
  records=load(d/'observed'/key)
  patches=load(d/'candidates'/key)
  for u,z in records.items():
   for i,answer in enumerate(z[4]):
    rule=plan['binding'][i]
    assert answer==bindcheck.check(rule,patches[u])
    sig=''
    if answer!='?':
     a,method=signatures(patches[u])[rule['name']][0];sig=str(a)
    table.append([key,u,i,rule['origin'],rule['support'],rule['name'],rule['nargs'],' '.join(rule['keywords']),rule['dotted'],answer,sig])
 with open('calls.csv','w',newline='',encoding='utf8') as f:
  w=csv.writer(f);w.writerow('key,uid,rule,origin,support,name,args,keywords,dotted,result,signature'.split(','));w.writerows(table)
 print(len(table))
def inspect(key,u):
 d=P('test')
 q=load(d/'queries'/key);plan=load(d/'plans'/key)
 f,v,n,clone,b=load(d/'observed'/key)[u]
 issue=q['issue'].split('Requirements:')[0].replace('\\n','\n').splitlines()
 for j,r in enumerate(plan['rules']):
  if r[-1]:print('missing' if j in v else 'check scope',r,issue[r[4]-1][:200] if r[4] else '')
 for j,a in enumerate(b):
  if a!='?':print(plan['binding'][j],a)
if __name__=='__main__':
 if len(sys.argv)==1:audit()
 else:inspect(*sys.argv[1:])
