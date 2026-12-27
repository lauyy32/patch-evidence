from selectbank import *
import random
budgets=[0,4,12,24]
def pair_order(lst,head):
 seen=set(head);out=[]
 for u,m in lst:
  for k in [(u,0),(u,m)]:
   if k not in seen:out.append(k);seen.add(k)
 return out
def relation(f,x,key,chosen):
 u,m=key;s=(u,0)
 if not m or s not in chosen or s not in x or x[s][0]!='ok' or gap(f[s],x[s]):return []
 new=gap(f[key],x.get(key));why=[]
 for k in new:
  if k.startswith('!'):
   why.append('exception');continue
  b=field(f,u,0,k);v=field(f,u,m,k);c=field(x,u,0,k);w=field(x,u,m,k)
  if not b or not c or not close(b,c):continue
  if close(b,v) and not close(c,w):why.append('invariant:'+k)
  elif not close(b,v) and close(c,w):why.append('stuck:'+k)
  elif 4<=m<=9 and fit(f,u,k) and linear(b,v,m) and not linear(c,w,m):why.append('scale:'+k)
  elif finite(b) and finite(v) and finite(w) and finite(c) and (float(v[1:])-float(b[1:]))*(float(w[1:])-float(c[1:]))<0:why.append('reverse:'+k)
 return why
def decide(f,x,chosen,strict=False):
 valid=[k for k in chosen if k in x]
 flags=0;first='';proof='';count=0;hits=0
 for k in valid:
  if x[k][2]:hits+=1
  match=gap(f[k],x[k])
  if not match:continue
  rel=relation(f,x,k,chosen)
  if rel and not proof:proof=k[0]+'@'+str(k[1])+' '+','.join(rel)
  if strict and k[1] and not rel:continue
  count+=1
  if not first:first=k[0]+'@'+str(k[1])+' '+','.join(match)
 return dict(reject=int(bool(count)),covered=int(hits>0),valid=len(valid),hit=hits,witness=first,proof=proof)
def main():
 control=corpus('control');candidate=corpus('blind');bank=read(W/'bank.json')
 results=[];orders0={};rand=[]
 for t,info in read(W/'index.json').items():
  f=control.get(t,{}).get('fix',{});b=control.get(t,{}).get('bug',{})
  h,l=orders(t,f,b);assert [list(k) for k in h+l]==bank[t]
  for a in sorted(info['arms']):
   x=candidate.get(t,{}).get(a,{})
   prefix={k:x[k] for k in h if k in x}
   runs=rank(t,f,b,h,l,prefix)
   runs['Pair']=pair_order(runs['Amplify'],h)
   runs['Relation']=runs['Pair']
   orders0[a]={}
   for name,seq in runs.items():
    assert len(seq)==len(l)==len(set(seq)) and not set(h)&set(seq)
    orders0[a][name]=h+seq[:24]
    for n in budgets:
     chosen=h+seq[:n]
     pred=decide(f,{k:x[k] for k in chosen if k in x},chosen,name=='Relation')
     results.append(dict(task=t,arm=a,method=name,budget=n,slots=len(chosen),**pred))
   for rep in range(30):
    ls=random.Random(sha(t+'|'+str(rep))).sample(l,min(len(l),24))
    for n in budgets[1:]:
     sel=h+ls[:n]
     rand.append(dict(task=t,arm=a,run=rep,budget=n,reject=decide(f,{k:x[k] for k in sel if k in x},sel)['reject']))
   results.append(dict(task=t,arm=a,method='Ceiling',budget=-1,slots=len(h+l),**decide(f,x,h+l)))
 write(O/'predictions.csv',results);write(O/'random.csv',rand);save(O/'orders.json',orders0)
 print(len(results),len(orders0))
if __name__=='__main__':main()
