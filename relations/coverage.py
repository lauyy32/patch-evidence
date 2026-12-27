"""Supplemental, outside both locks. Read the blind traces without correctness labels.
FullDiff in frozen predict.hits falls through to the rule branch.
Do not overwrite that column. Compute the actual full direct prediction separately.
"""
from predict import *
from freeze import check
def diagnose():
 for stage in ['protocol','prediction','confirmation']:check(stage)
 banks=read(W/'bank.json');idx=read(W/'index.json')
 out=[];examples=[];plan={};sc=collections.Counter()
 for t,info in idx.items():
  c=traces(t,'control')[0];f=c['fix'];b=c['bug']
  bank=list(map(tuple,banks[t]));rules=learn(f,b,bank)
  g,targets,_=traces(t,'blind');head=starts(t,bank,f,b)
  for a in sorted(info['arms']):
   x=g.get(a,{});target=targets.get(a,'')
   direct=hits('Diff',bank,f,x,target,rules)
   rule=hits('FullRule',bank,f,x,target,rules)
   assert rule==hits('FullDiff',bank,f,x,target,rules)
   law=hits('LawOnly',bank,f,x,target,rules)
   raw=hits('Guide',[k for k in bank if not k[1]],f,x,target,rules)
   reachable=lambda k:valid(x.get(k)) and any(s.rsplit('.',1)[0]==target for s in x[k][2])
   started=[k for k in bank if reachable(k)]
   eligible=[(k,i) for k in started if k[1] and ok(x[k]) and ok(x.get((k[0],0))) for i in rules[k][1] if i in x[k][3] and i in x[k[0],0][3]]
   status=lambda k:x[k][0] if k in x else 'missing'
   sc.update(status(k) for k in bank if not valid(x.get(k)))
   out.append(dict(task=t,arm=a,touched=len(started),raw=int(bool(raw)),law_pairs=len(eligible),law_violations=len(law),rules=len(rule),direct=len(direct),direct_raw=sum(not k[1] for k,w in direct),full_direct=int(bool(direct)),full_rule=int(bool(rule)),escaped=sum(w.startswith('escape/') for k,w in rule)))
   for kind,h in [('direct',direct),('rule',rule),('law',law)]:
    for (u,m),w in h:
     examples.append(dict(task=t,arm=a,kind=kind,seed=u,mode=m,status=status((u,m)),reason=w,base=status((u,0)),check='|'.join(rules[u,m][0]),support=' '.join(map(str,rules[u,m][2])),target=int(bool(reachable((u,m))))))
 write(O/'coverage.csv',out);write(O/'examples.csv',examples)
 print(sc.most_common(10))
 for p in ['coverage.csv','examples.csv']:print(p,sha((O/p).read_bytes()),(O/p).stat().st_size)
if __name__=='__main__':diagnose()
