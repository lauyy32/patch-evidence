"""Link locked projections to public results. No imports of submitted programs."""
from freeze import *
from synthesis import compare
import itertools,collections,statistics,math,csv
from statistics import mean
import numpy as np
methods='prior uniform small overlap symbol strict interface output example anchored perturb route evidence reversed permuted after_symbol'.split()
def vote(m,j,k,z,pr,order):
 cs=z['candidates'];x,y=cs[j],cs[k]
 def diff(a,b):return int(a>b)-int(a<b)
 if m=='prior':return diff(pr[j],pr[k])
 if m=='uniform':return 0
 if m=='small':return diff(y['size'],x['size'])
 if m=='overlap':return diff(x['overlap'],y['overlap'])
 if m in ('symbol','after_symbol'):
  if x['missing'] is None or y['missing'] is None:v=0
  else:v=diff(bool(y['missing']),bool(x['missing']))
  if v or m=='symbol':return v
  m='evidence'
 if m=='permuted':j,k=order[j],order[k];m='evidence'
 if m=='reversed':return -compare(j,k,z['evidence'])
 return compare(j,k,z['evidence'],m)
def plan(i,z,pr):
 cs=z['candidates'];idx=list(range(len(cs)));pairs=list(itertools.combinations(idx,2))
 order=sorted(idx,key=lambda j:sha(('placebo'+i+cs[j]['key']).encode()))
 def best(ids):
  hi=max(pr[j] for j in ids);return [j for j in ids if pr[j]==hi]
 def survivors(ids,v):
  lost={k if s==1 else j for (j,k),s in zip(pairs,v) if s and j in ids and k in ids}
  return [j for j in ids if j not in lost] or ids
 result={}
 for m in methods:
  v=[vote(m,j,k,z,pr,order) for j,k in pairs]
  ids=idx
  if m=='after_symbol':
   ids=survivors(idx,result['symbol']['v']);ids=survivors(ids,result['evidence']['v'])
  else:ids=survivors(idx,v)
  result[m]=dict(v=v,pool=ids if m=='uniform' else best(ids))
 return pairs,result
def summarize(obs,seed=731):
 def pct(x):return round(x*100,4)
 n=len(obs);a=np.array([t['score']-t['base'] for t in obs]);rng=np.random.default_rng(seed)
 ci=np.percentile(a[rng.integers(0,n,(10000,n))].mean(axis=1),[2.5,97.5])
 nz=a[np.abs(a)>1e-12];th=abs(sum(nz))-1e-12
 if len(nz)<=16:p=mean(int(abs(sum(x*y for x,y in zip(s,nz)))>=th) for s in itertools.product([-1,1],repeat=len(nz)))
 else:p=(1+sum(abs(rng.choice([-1,1],size=(20000,len(nz)))@nz)>=th))/20001
 def sub(f):
  v=[a[j] for j,t in enumerate(obs) if f(t)]
  return pct(mean(v)) if v else None
 leave=[sub(lambda t:t['repo']!=k) for k in sorted({q['repo'] for q in obs})]
 return dict(n=n,units=sum(t['units'] for t in obs),base=pct(mean(t['base'] for t in obs)),score=pct(mean(t['score'] for t in obs)),pp=pct(mean(a)),lo=pct(ci[0]),hi=pct(ci[1]),p=round(float(p),6),win=int(sum(a>1e-12)),loss=int(sum(a< -1e-12)),leave_min=min(leave),half0=sub(lambda t:t['half']==0),half1=sub(lambda t:t['half']==1),**{k:sum(t[k] for t in obs) for k in ('active','changes','hits','misses')})
def write(p,ds):
 with p.open('w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,list(ds[0]),lineterminator='\n');w.writeheader();w.writerows(ds)
def outcomes():
 zs=read(L/'predictions.json');identity=read(L/'identity.json');dev=set(read(L/'calibration.json'));assert len(dev)==93 and not set(zs)&dev
 labels={};priors={};meta={};missing={}
 for m in models:
  f=L/'results'/(m+'.json')
  if not f.exists():continue
  t=read(f)
  if not isinstance(t.get('resolved'),list):raise ValueError((m,list(t)[:20]))
  ok=set(t['resolved']);skip=set(t.get('no_generation',[])+t.get('no_logs',[]))
  if 'unresolved' in t:skip|=(set(zs)-ok-set(t['unresolved']))
  labels[m]=(ok,skip);priors[m]=len(ok&dev)
  meta[m]=dict(digest=digest(f),keys=sorted(t),calibration=priors[m])
 tabs=[];rows=[];dist=[];cands=[];active=[];total=collections.Counter()
 for i,z in zs.items():
  cs=z['candidates'];systems=[sorted(identity[i][c['key']])[0] for c in cs]
  bad=[m for m in systems if m not in labels or i in labels[m][1]]
  if bad:missing[i]=bad;continue
  y=[int(i in labels[m][0]) for m in systems];pr=[priors[m] for m in systems]
  half=int(sha(i.encode()),16)%2;pairs,plans=plan(i,z,pr)
  total.update(z['counts']);total['candidates']+=len(cs);total['heterogeneous_tasks']+=len(set(y))==2;total['pairs']+=len(pairs)
  total['mixed_pairs']+=sum(y[j]!=y[k] for j,k in pairs)
  for j,c in enumerate(cs):cands.append(dict(task=i,repo=z['repo'],index=j,sha256=c['key'],system=systems[j],calibration=pr[j],resolved=y[j]))
  for kind in ['return','guard']:
   ds=[r for r in z['divergences'] if r['kind']==kind]
   total[kind+'_tasks']+=bool(ds)
   total[kind+'_pairs']+=sum(any(None not in (r['observed'][j],r['observed'][k]) and r['observed'][j]!=r['observed'][k] for r in ds) for j,k in pairs)
  total['has_contract']+=bool(z['evidence'])
  total['has_strict']+=any(t['family'] in ('interface','example','output') for t in z['evidence'])
  for f in ['example','output','interface','route','anchored','perturb']:
   vals=[t for t in z['evidence'] if t['family']==f]
   total[f+'_rules']+=len(vals);total[f+'_tasks']+=bool(vals)
  def avg(indices):return mean(y[j] for j in indices)
  def chosen(m):
   return [y[j] if v==1 else y[k] if v==-1 else (y[j]+y[k])/2 for (j,k),v in zip(pairs,choices(m))]
  def choices(m):
   return [v or (0 if m=='uniform' else r) for v,r in zip(plans[m]['v'],plans['prior']['v'])]
  for m,b in plans.items():
   ctrl='symbol' if m=='after_symbol' else 'prior'
   a=b['pool'];base=plans[ctrl]['pool'];vals=chosen(m);ref=chosen(ctrl)
   common=dict(task=i,repo=z['repo'],half=half,policy=m,ref=ctrl)
   rows.append(dict(**common,scope='pool',units=1,score=avg(a),base=avg(base),active=int(any(b['v'])),changes=int(a!=base),hits=int(avg(a)>avg(base)),misses=int(avg(a)<avg(base)),selected=' '.join(map(str,a))))
   rows.append(dict(**common,scope='pairs',units=len(pairs),score=mean(vals),base=mean(ref),active=sum(bool(v) for v in b['v']),changes=sum(x!=t for x,t in zip(choices(m),choices(ctrl))),hits=sum(bool(v) and y[j]!=y[k] and vals[n]==1 for n,((j,k),v) in enumerate(zip(pairs,b['v']))),misses=sum(bool(v) and y[j]!=y[k] and vals[n]==0 for n,((j,k),v) in enumerate(zip(pairs,b['v']))),selected=''))
  for n,(j,k) in enumerate(pairs):
   dist.append(dict(task=i,left=j,right=k,yA=y[j],yB=y[k],**{m:b['v'][n] for m,b in plans.items()}))
   if plans['evidence']['v'][n]:
    active.append(dict(task=i,left=j,right=k,observations=[r for r in z['evidence'] if r['family']!='route' and None not in (r['verdict'][j],r['verdict'][k]) and r['verdict'][j]!=r['verdict'][k]]))
 assert rows
 for scope in ('pool','pairs'):
  for m in methods:
   ds=[r for r in rows if r['policy']==m and r['scope']==scope]
   x=dict(scope=scope,method=m,ref=ds[0]['ref'],**summarize(ds))
   tabs.append(x);print(scope,m,x['n'],x['pp'],x['lo'],x['hi'],x['active'],x['changes'],x['hits'],x['misses'])
 print('missing',len(missing),total)
 save(L/'counts.json',dict(total));save(L/'incomplete.json',missing);save(L/'upstream.json',meta);save(L/'active.json',active)
 for file,a in [('scores',tabs),('tasks',rows),('pairs',dist),('candidates',cands)]:write(L/(file+'.csv'),a)
if __name__=='__main__':verify();outcomes()
