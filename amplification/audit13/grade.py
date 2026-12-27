"""Recompute all nine ordered strategies using fixed or regenerated reference panels."""
from cold import *
from audit import traces
from predict import rank,decide,orders,pair_order,weak,finite,fit,linear,field
def grade(tag):
 alt=tag=='rebuilt'
 dst=HERE/tag;dst.mkdir(exist_ok=True)
 run.A=CA if alt else A
 evidence.O=dst
 ctrl=evidence.corpus('control')
 bank=read(CW/'rebuilt-bank.json') if alt else read(W/'bank.json')
 labels=read(O/'labels.json');ix=read(W/'index.json')
 orig={(r['arm'],r['method'],int(r['budget'])):r for r in rows(O/'predictions.csv')}
 records=[];signals=collections.Counter()
 for i,tasks in enumerate(read(W/'batches.json')):
  fname=f'blind{i}.gz'
  f=HERE/'alternate/archive'/fname
  if not alt or not f.exists():f=CA/fname
  data=traces(f)
  assert len(data)==2*sum(len(bank[t])*len(ix[t]['arms']) for t in tasks),f
  for t in tasks:
   f0,b=ctrl[t]['fix'],ctrl[t]['bug'];h,l=orders(t,f0,b)
   assert [list(k) for k in h+l]==bank[t]
   for arm in ix[t]['arms']:
    xx={}
    for k in h+l:
     v=data[(t,arm,*k,0)];other=data[(t,arm,*k,1)]
     if v!=other:continue
     sites,flags,status,values=v.split('\t')
     if status!='ok' and not status.startswith(('exjava.lang.','exjava.io.','exjava.util.','exorg.apache.commons.','exorg.jsoup.','excom.google.gson.','excom.fasterxml.jackson.')):continue
     xx[k]=(status,dict(z.split('=',1) for z in values.split(';') if z),flags[1]=='1',sites)
    prefix={k:xx[k] for k in h if k in xx}
    for k in h+l:
     u,m=k
     if m:continue
     for key in weak(f0[k],xx.get(k)):
      signals['tiny']+=1
      if k in h:signals['initial']+=1
      if not fit(xx,u,key):continue
      signals['fits']+=1
      for j in range(4,10):
       v0=field(xx,u,0,key);v1=field(xx,u,j,key);v2=field(f0,u,j,key)
       if finite(v1) and not linear(v0,v1,j) and linear(v0,v2,j):
        signals['confirmed']+=1;break
    runs=rank(t,f0,b,h,l,prefix)
    runs['Pair']=pair_order(runs['Amplify'],h);runs['Relation']=runs['Pair']
    for name,seq in runs.items():
     for n in [0,4,12,24]:
      q=h+seq[:n];d=decide(f0,{k:xx[k] for k in q if k in xx},q,name=='Relation')
      r=orig[arm,name,n]
      records.append(dict(task=t,arm=arm,label=labels[arm],method=name,n=n,old=int(r['reject']),**d))
  del data
 write(dst/'regrade.csv',records)
 report={'signals':dict(signals)}
 for name in runs:
  g=[z for z in records if z['method']==name and z['n']==12]
  report[name]=dict(TP=sum(z['reject']*(1-z['label']) for z in g),FP=sum(z['reject']*z['label'] for z in g),changed=sum(z['old']!=z['reject'] for z in g),covered=sum(z['covered'] for z in g),valid=sum(z['valid'] for z in g))
 report['total_changed']=sum(z['old']!=z['reject'] for z in records)
 report['changed_tasks']=dict(collections.Counter(z['task'] for z in records if z['old']!=z['reject']))
 print(tag,{k:report[k] for k in ('Pair','Diff','Diverse','signals','total_changed','changed_tasks')},flush=True)
 save(dst/'result.json',report)
if __name__=='__main__':
 for tag in ['fixed','rebuilt']:grade(tag)
