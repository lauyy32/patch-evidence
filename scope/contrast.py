"""Decompose reference agreement into scope, evidence and polarity before inspecting queries."""
from collections import Counter
from recover import *
def prepare(q,peers,ref):
 a,b,_=anchors(q['issue'])
 n=len(peers)
 supports=Counter(key for p in peers for key in p['facts'])
 paths=Counter(f for p in peers for f in p['code'])
 opposite=lambda r:(*r[:-1],'+' if r[-1]=='-' else '-')
 proposal=set(ref['facts'])
 z={}
 for r in sorted(proposal|{e for e,count in supports.items() if count>=3}):
  f,k,v,s=r
  witness=bool(words(v)&a)
  need=bool(words(v)&b)
  # Relative to other implementations touching the same file, could this be an incidental detail?
  local=paths[f];votes=supports[r];rev=supports[opposite(r)]
  mass=(votes+1)/(local+2)
  scope=(local+1)/(n+2)
  if r in proposal:
   kind='both' if votes>=3 else 'single'
  else:kind='peer'
  backed=need or (witness and votes>=2)
  role='name' if k=='symbol' else 'use'
  # Two branches: unusual reference effects explicitly mentioned vs transferable sibling effects.
  labels=[kind,kind+role,kind+('Spec' if backed else 'NoSpec'),kind+s]
  if backed:labels.append('named'+role)
  if rev:labels.append('conflict')
  if votes>=3 and mass>=.67:labels.append('core')
  if k in ('call','literal','raise','guard','exit') and witness:labels.append(k)
  z[r]=(labels,mass,scope)
 return z
GROUPS=[a+b for a in ('both','single','peer') for b in ('','name','use','Spec','NoSpec','+','-')]+['namedname','nameduse','conflict','core','call','literal','raise','guard','exit']
def contrast(plan,x):
 counts={g:[0,0,0,0,0,0] for g in GROUPS}
 remote={(k,v,s) for p,k,v,s in x['facts']}
 for r,(labels,mass,scope) in plan.items():
  f,k,v,s=r
  hit=r in x['facts']
  # When location is underdetermined, search for the same effect in a different file.
  alt=(k,v,s) in remote
  rev=(*r[:-1],'+' if s=='-' else '-') in x['facts']
  for g in labels:
   a=counts[g];a[0]+=1
   a[1]+=hit;a[2]+=alt;a[3]+=rev
   a[4]+=(1-mass)*alt
   a[5]+=mass*scope*(not alt)
 z=[]
 for a in counts.values():
  m=max(1,a[0]);z.extend([a[0],a[1],a[0]-a[2],a[1]/m,a[2]/m,a[3]/m,a[4]/m,a[5]/m])
 return z
