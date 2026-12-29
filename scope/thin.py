"""Post-reveal diagnostic: change only the amount of peer evidence, never retrain on held-out labels."""
from observe import *
from collections import Counter
from grade import read,write
def resample(arg):
 r,dist=arg;k=r['key'];root=P('test')
 q=load(root/'queries'/k)
 q['issue']=re.split(r'(?i)(?:Requirements|New interfaces introduced):',q['issue'])[0].replace('\\n','\n')
 obs=donors(q)
 ref=read_patch(load(root/'reference'/k))
 nmap={i:infer(q,obs[:i]) for i in set(dist)}
 out={}
 for u,p in load(root/'candidates'/k).items():
  size=dist[int(h('size18'+k+u),16)%len(dist)]
  fs,v,n=features(q,obs[:size],nmap[size],ref,read_patch(p))
  # Only arms using features 0..3 are fit below. Store zero summaries for unused columns.
  out[u]=[fs+[[0,0,0],[0],[0]],v,n,min(size,len(obs)),[]]
 dump(P('thin/observed')/k,out)
def fit():
 sizes=sorted(z[-2] for r in read('multi_plan.csv') for z in load(P('other/plans')/r['key']).values())
 print('eligible peer counts',Counter(sizes),flush=True)
 with ProcessPoolExecutor(max_workers=4) as ex:list(ex.map(resample,[(r,sizes) for r in cohort('test')]))
 import learn
 learn.cohort=lambda g:cohort('test' if g=='thin' else g)
 original=learn.matrix
 learn.matrix=lambda g:original('thin' if g=='test' else g)
 learn.arms={a:learn.arms[a] for a in ('peer','select','gold','joint')}
 learn.run('thin')
def analyze():
 import grade
 from collections import defaultdict
 reg,d,_=grade.load()
 th={(r['key'],r['uid']):r for r in read('thin_pred.csv')}
 out=[];diag=[]
 assert len(th)==35963
 for name in ('original','mask','thinned'):
  t=defaultdict(list)
  for k,v in d.items():
   for u,y,f,c,a,b,ok in v:
    r=th[k,u];p=f.copy()
    if name=='mask' and not int(r['applicable']):p.update(select=p['peer'],joint=p['gold'])
    if name=='thinned':
     for j in ('select','peer','joint','gold'):p[j]=float(r[j])
    n=a if name=='original' else int(r['applicable'])
    t[k].append((u,y,p,n))
  for m,b in [('select','peer'),('joint','gold')]:
   out.append(dict(setting=name,active=sum(r[3]>0 for v in t.values() for r in v),**grade.paired(t,reg,t,m,b)))
 write('thinning.csv',out)
 # Historical decisions under two base rates, including false acceptance and false rejection.
 for k,rows in d.items():
  for u,y,f,c,a,b,ok in rows:
   z=th[k,u]
   diag.append(dict(key=k,uid=u,n=z['clone'],applicable=z['applicable'],**{m:int(float(z[m])>=.5) for m in ['peer','select','gold','joint']}))
 write('thinned_decisions.csv',diag)
 print(out)
if __name__=='__main__':
 if sys.argv[1:]==['run']:fit()
 analyze()
