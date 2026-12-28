"""Offline regrading. Only 'reveal' opens test/labels. No scientific dependencies."""
import csv,io,gzip,json,random,sys,hashlib,itertools
from collections import defaultdict,Counter
from pathlib import Path as P
from statistics import mean
def sha(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def write(p,rows):
 with open(p,'w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def read(p):
 with open(p,encoding='utf8',newline='') as f:return list(csv.DictReader(f))
def pack(p,b):P(p).write_bytes(gzip.compress(b,compresslevel=6,mtime=0))
def freeze():
 a=read('test_pred.csv');counts=Counter(r['key'] for r in a)
 assert {r['key']:int(r['n']) for r in read('test_observe.csv')}==counts and len(a)==35963
 assert set(counts)=={r['key'] for r in read('test_plan.csv')}
 assert len(set((r['key'],r['uid']) for r in a))==len(a)
 for r in a:
  if r['applicable']=='0':
   for m,b in [('blind','vote'),('full','freq'),('joint','gold'),('select','peer')]:assert r[m]==r[b]
  assert all(0<=float(r[k])<=1 for k in list(r)[9:])
 pack('predictions.csv.gz',P('test_pred.csv').read_bytes())
 locks={p:sha(p) for p in 'test_plan.csv test_observe.csv predictions.csv.gz cohort.csv prior.txt recover.py contrast.py learn.py observe.py bindcheck.py explicit.py partition.py download.py PLAN.md grade.py'.split()}
 locks['test_pred.csv']=sha('test_pred.csv')
 P('pred.lock').write_text(json.dumps(locks,sort_keys=True,indent=2)+'\n',encoding='utf8')
def reveal():
 # Only call after publishing pred.lock.
 out={}
 for row in read('test_plan.csv'):
  k=row['key']
  with gzip.open(P('test/labels')/k,'rt',encoding='utf8') as f:y=json.load(f)
  out[k]={u:('?' if min(v)!=max(v) else str(v[0]))+str(len(v)) for u,v in y.items()}
 # Compress by following the exact SHA-locked prediction order.
 rows=read('test_pred.csv')
 assert sum(map(len,out.values()))==len(rows)
 P('answers.txt').write_bytes(('\n'.join(out[r['key']][r['uid']] for r in rows)+'\n').encode())
def validate():
 for p,v in json.loads(P('pred.lock').read_bytes()).items():
  if p=='test_pred.csv':assert hashlib.sha256(gzip.decompress(P('predictions.csv.gz').read_bytes())).hexdigest()==v
  else:assert sha(p)==v,p
def load():
 validate()
 with gzip.open('predictions.csv.gz','rt',encoding='utf8',newline='') as f:a=list(csv.DictReader(f))
 y=P('answers.txt').read_text().splitlines()
 assert len(a)==len(y)==35963
 reg={r['key']:r for r in read('cohort.csv')}
 assert not ({r['repo'] for r in reg.values() if r['group']=='dev'}&{r['repo'] for r in reg.values() if r['group']=='test'})
 arms=list(a[0])[9:]+['accept','deny','bindBlind','bindFull']
 data=defaultdict(list)
 for r,l in zip(a,y):
  if l[0]=='?':continue
  p={m:float(r[m]) for m in arms[:-4]}
  p.update(accept=1.,deny=0.,bindBlind=0. if int(r['incompatible']) else p['blind'],bindFull=0. if int(r['incompatible']) else p['full'])
  data[r['key']].append((r['uid'],int(l[0]),p,int(r['clone']),int(r['applicable']),int(r['incompatible']),int(r['bound'])))
 print('unique, additional copies, conflicts, tasks, repos',len(a),sum(int(l[1:])-1 for l in y),sum(l[0]=='?' for l in y),len(data),len({reg[k]['repo'] for k in data}))
 return reg,data,arms
def metric(rows,m):
 n=len(rows);s=sum(r[1] for r in rows)
 a=sorted(rows,key=lambda r:(-r[2][m],r[0]))
 tp=sum(y for _,y,p,*_ in a if p[m]>=.5)
 fp=sum(1-y for _,y,p,*_ in a if p[m]>=.5)
 j=(n+3)//4
 u=v=0
 for _,block in itertools.groupby(a,key=lambda r:r[2][m]):
  t=[b[1] for b in block];pos=sum(t);u+=(v+pos/2)*(len(t)-pos);v+=pos
 return dict(n=n,passed=s,correct=tp+n-s-fp,FA=fp,FR=s-tp,acc=(tp+n-s-fp)/n,
             first=a[0][1],auc=u/(s*(n-s)) if s*(n-s) else None,q=sum(b[1] for b in a[:j])/j)
def aggregate(ms):
 return dict(tasks=len(ms),n=sum(r['n'] for r in ms),passed=sum(r['passed'] for r in ms),
             correct=sum(r['correct'] for r in ms),FA=sum(r['FA'] for r in ms),FR=sum(r['FR'] for r in ms),
             macro=round(mean(r['acc'] for r in ms),7),top1=sum(r['first'] for r in ms),
             mixed=sum(r['auc']!=None for r in ms),auc=round(mean(r['auc'] for r in ms if r['auc']!=None),7),
             quarter=round(mean(r['q'] for r in ms),7))
def paired(keys,reg,data,m,b):
 by=defaultdict(list);w=l=0;src=defaultdict(list)
 for k in keys:
  d=0
  for _,y,p,*_ in data[k]:
   change=int((p[m]>=.5)==y)-int((p[b]>=.5)==y)
   w+=int(change>0);l+=int(change<0);d+=change
  by[reg[k]['repo']].append(d/len(data[k]));src[reg[k]['source']].append(d/len(data[k]))
 sums=[sum(g) for g in by.values()];ns=[len(g) for g in by.values()]
 rng=random.Random(1801)
 draws=[]
 for _ in range(5000):
  ix=rng.choices(range(len(by)),k=len(by))
  draws.append(sum(sums[j] for j in ix)/sum(ns[j] for j in ix))
 draws.sort();loo=min((sum(sums)-s)/(len(keys)-n) for s,n in zip(sums,ns))
 d={s:round(mean(z),7) for s,z in sorted(src.items())}
 return dict(method=m,base=b,win=w,loss=l,net=w-l,macro=round(sum(sums)/len(keys),7),
             lo=round(draws[124],7),hi=round(draws[4874],7),repo=round(mean(map(mean,by.values())),7),
             positive=sum(x>1e-12 for x in sums),negative=sum(x< -1e-12 for x in sums),
             minLOO=round(loo,7),**d)
def grade():
 reg,data,arms=load()
 tasks=[];totals=[];effects=[]
 for subset in ['all','different']:
  sub={k:[r for r in b if subset=='all' or not r[3]] for k,b in data.items()}
  sub={k:b for k,b in sub.items() if b}
  for m in arms:
   ms=[dict(key=k,method=m,**metric(b,m)) for k,b in sub.items()]
   if subset=='all':tasks+=ms
   totals.append(dict(subset=subset,method=m,**aggregate(ms)))
  for m,b in [('blind','vote'),('full','freq'),('blind','peer'),('full','gold'),('blind','loose'),('blind','transfer'),
              ('full','context'),('select','peer'),('joint','gold'),('rich','spec'),('bindBlind','blind'),('bindFull','full')]:
   effects.append(dict(subset=subset,**paired(list(sub),reg,sub,m,b)))
 write('summary.csv',totals);write('effects.csv',effects);write('per_task.csv',tasks)
 rows=[]
 for k,b in data.items():
  for u,y,p,clone,app,fail,ok in b:
   if fail or (p['blind']>=.5)!=(p['vote']>=.5) or (p['full']>=.5)!=(p['freq']>=.5):
    rows.append(dict(key=k,uid=u,y=y,clone=clone,active=app,bindingFail=fail,**{m:int(p[m]>=.5) for m in ('vote','blind','freq','full')}))
 write('changes.csv',rows)
 print('applicable, any binding, incompatible, rejected by archive',sum(r[4]>0 for b in data.values() for r in b),
       sum(r[5]+r[6]>0 for b in data.values() for r in b),sum(r[5]>0 for b in data.values() for r in b),
       sum(r[5]>0 and not r[1] for b in data.values() for r in b))
if __name__=='__main__':
 assert __debug__
 if sys.argv[1:] == ['freeze']:freeze()
 elif sys.argv[1:] == ['reveal']:validate();reveal();grade()
 else:grade()
