"""Blind offline acquisition: rank() only receives prefix observations. Each method pays for every query."""
from corpus import *
import random
budgets=[0,4,12,24]
methods='Guide Off Value Path Tiny Diff Diverse DirectOff DirectGuide Raw AssertOnly LawOnly Random'.split()
def ordkey(t,k):return sha(t+str(k))
def unique(seq,fn):
 seen=set();front=[];later=[]
 for k in seq:
  sig=fn(k);(later if sig in seen else front).append(k);seen.add(sig)
 return front+later
def starts(t,bank,f,b):
 return sorted((k for k in bank if not k[1]),key=lambda k:(-int(diff(f[k],b.get(k))),not k[0].startswith('dev'),not bool(f[k][2]),not bool(assertions(f[k])),ordkey(t,k)))[:4]
def hints(f,prefix):
 signals={}
 for k,x in prefix.items():
  if not ok(x):continue
  v=f[k]
  changed=[i for i in v[3].keys()&x[3].keys() if v[3][i]!=x[3][i]]
  tiny=any(near(v[3][i],x[3][i]) for i in changed)
  values=bool(changed or v[3].keys()!=x[3].keys())
  path=bool(v[2]^x[2])
  if values or path:signals[k[0]]=dict(Value=values,Path=path,Tiny=tiny,Guide=True)
 return signals
def rank(t,bank,f,b,rules,head,prefix):
 assert set(prefix)<=set(head)
 signals=hints(f,prefix)
 extra=[k for k in bank if k not in head]
 def h(k):return ordkey(t,k)
 def d(k):return int(diff(f[k],b.get(k)))
 direct=sorted(extra,key=lambda k:(-d(k),not bool(f[k][3]),h(k)))
 diverse=unique(direct,lambda k:tuple(sorted(f[k][3].items())))
 def static(k):
  check,law,_=rules[k]
  return (-d(k),not bool(check or law),not bool(f[k][2]),not k[0].startswith('dev'),not bool(check),not bool(law),h(k))
 def schedule(name):
  active=[u for u,r in signals.items() if r.get(name)]
  def affinity(k):
   if k[0] in active:return 2.
   return max([len(f[k][2]&f[u,0][2])/max(1,len(f[k][2]|f[u,0][2])) for u in active]+[0.])
  baseline=sorted(extra,key=static)
  guided=sorted(extra,key=lambda k:(-affinity(k),static(k)))
  # Reserve every other turn for the best remaining static alternative.
  order=[];seen=set(head)
  for i in range(24):
   if len(seen)==len(bank):break
   seq=guided if i%2==0 else baseline
   k=next(k for k in seq if k not in seen)
   if k[1] and rules[k][1] and not rules[k][0] and (k[0],0) not in seen:k=(k[0],0)
   order.append(k);seen.add(k)
  return order
 runs={name:schedule(name) for name in ['Guide','Off','Value','Path','Tiny']}
 runs.update(Diff=direct,Diverse=diverse,Raw=sorted(extra,key=lambda k:(bool(k[1]),static(k))),
             Random=sorted(extra,key=h),DirectGuide=runs['Guide'],DirectOff=runs['Off'],
             AssertOnly=runs['Guide'],LawOnly=runs['Guide'])
 return {name:head+seq[:24] for name,seq in runs.items()},signals
def hits(name,seq,f,x,target,rules):
 selected=set(seq);res=[]
 for k in seq:
  y=x.get(k)
  if not valid(y):continue
  if name in ('Diff','Diverse','DirectOff','DirectGuide'):
   if diff(f[k],y):res.append((k,'diff'))
   continue
  if not any(s.rsplit('.',1)[0]==target for s in y[2]):continue
  checks,laws,_=rules[k];u,m=k
  if name!='LawOnly' and checks and not ok(y):
   if y[0]=='assert' and y[1] and y[1][-1] in checks:
    res.append((k,'assert/'+y[1][-1]));continue
   if y[0].startswith('ex') and u.startswith('dev.'):
    res.append((k,'escape/'+y[0]));continue
  if name=='AssertOnly' or not m or not ok(y) or (u,0) not in selected:continue
  base0=x.get((u,0))
  if not ok(base0):continue
  for i in laws:
   if i in y[3] and i in base0[3] and not near(y[3][i],base0[3][i]):
    res.append((k,'same/'+i));break
 return res
def main():
 banks=read(W/'bank.json');idx=read(W/'index.json')
 out=[];qc={};plans={};confirm={};rand=[];seeds=[]
 for t,info in idx.items():
  control=traces(t,'control')[0];f=control['fix'];b=control['bug']
  bank=list(map(tuple,banks[t]));head=starts(t,bank,f,b);rules=learn(f,b,bank)
  groups,targets,qc[t]=traces(t,'blind');confirm[t]={}
  for a in sorted(info['arms']):
   x=groups.get(a,{});target=targets.get(a,'')
   prefix={k:x[k] for k in head if k in x}
   runs,sig=rank(t,bank,f,b,rules,head,prefix);plans[a]=runs
   whole=hints(f,{k:y for k,y in x.items() if not k[1]})
   seeds.append(dict(task=t,arm=a,head=len(head),stable=sum(valid(x.get(k)) is True for k in bank),bank=len(bank),
                     paths=sum(q['Path'] for q in sig.values()),values=sum(q['Value'] for q in sig.values()),
                     tiny=sum(q['Tiny'] for q in sig.values()),total_tiny=sum(q['Tiny'] for q in whole.values()),
                     trigger=int(bool(sig)),divert=int(runs['Guide'][:len(head)+12]!=runs['Off'][:len(head)+12])))
   witnesses=set()
   def record(name,seq,n):
    proof=hits(name,seq,f,x,target,rules)
    w,why=proof[0] if proof else (('',0),'')
    if proof:
     witnesses.add(w)
     if why.startswith('same/'):witnesses.add((w[0],0))
    out.append(dict(task=t,arm=a,method=name,n=n,slots=len(seq),reject=int(bool(proof)),seed=w[0],mode=w[1],reason=why))
   for name,seq in runs.items():
    assert len(set(seq))==len(seq)==min(len(head)+24,len(bank))
    for n in budgets:record(name,seq[:len(head)+n],n)
   record('FullDiff',bank,-1);record('FullRule',bank,-1)
   if witnesses:confirm[t][a]=sorted(witnesses)
   tail=[k for k in bank if k not in head]
   for j in range(30):
    seq=head+random.Random(sha(t+'|'+str(j))).sample(tail,min(12,len(tail)))
    rand.append(dict(arm=a,j=j,rule=int(bool(hits('Random',seq,f,x,target,rules))),direct=int(bool(hits('Diff',seq,f,x,target,rules)))))
 save(O/'orders.json',plans);save(O/'confirm.json',confirm);save(O/'blind-qc.json',qc)
 write(O/'predictions.csv',out);write(O/'signals.csv',seeds);write(O/'rand.csv',rand)
 print('blind predictions',len(out),'arms',len(seeds))
if __name__=='__main__':main()
