from certify import *
from freeze import check
import csv,statistics
def write(name,rows):
 with open(name+'.csv','w',encoding='utf8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def vote(v):
 a=v.count('1');b=v.count('0')
 return '?' if a==b else str(int(a>b))
def bit(y):return '?' if y==None else str(int(y))
def compare(rows,ref,others,field):
 ans=[]
 for n in others:
  diff=[]
  for repo in repos:
   part=[r for r in rows if r['repo']==repo]
   diff.append(sum(r[field] for r in part if r['method']==ref)-sum(r[field] for r in part if r['method']==n))
  obs=sum(diff);null=[sum(x*y for x,y in zip(diff,z)) for z in itertools.product((-1,1),repeat=len(diff))]
  ans.append(dict(method=n,net=obs,wins=sum(d>0 for d in diff),losses=sum(d<0 for d in diff),loo_min=obs-max(diff),loo_max=obs-min(diff),two_sided=sum(abs(v)>=abs(obs) for v in null)/len(null),delta=json.dumps(diff)))
 return ans
def external():
 metadata={};gold={};answer=defaultdict(dict)
 for l in Path('sealed.json').read_bytes().splitlines():
  z=json.loads(l)
  if 'implementations' in z:metadata=z['implementations']
  if 'case' in z:
   for j,r in enumerate(z['case']['tests']):gold[z['seq'],j]=bit(r['valid'])
  if 'implementation' in z:
   for j,r in enumerate(z.get('results',[])):answer[z['implementation']][z['seq'],j]=bit(r.get('valid'))
 # One representative per upstream source; collapse wrappers and known shared engines explicitly.
 dev={'python-jsonschema','python-fastjsonschema','cpp-jsoncons','go-gojsonschema','lua-jsonschema'}
 def src(n):
  if 'corvus' in n:return 'corvus'
  if n.endswith('-jsu'):return 'jsu'
  if n in ['js-ajv','js-ajv-plus']:return 'ajv'
  if n in ['python-jsonschema-rs','rust-jsonschema']:return 'jsonschema-rs'
  return metadata[n]['source'].rstrip('/').lower()
 names=list({src(n):n for n in reversed(sorted(metadata)) if n not in dev}.values());names.sort()
 table=[];source=[]
 for n in names:source.append(dict(implementation=n,repo=metadata[n]['source'],version=metadata[n].get('version','')))
 for i,j,y,b,seen in read('outside.json'):
  outputs=''.join(answer[n].get((i,j),'?') for n in names)
  table.append(dict(seq=i,j=j,seen=int(seen),gold=gold[i,j],learn=bit(y),basic=bit(b),vote=vote(outputs),outputs=outputs))
 assert len(gold)==len(table);write('external',table);write('sources',source)
def collect():
 matrix={};unstable={}
 for n,key in families():
  a,b=[Path('blind',key+'-'+order+'.txt').read_text().strip() for order in ['forward','reverse']]
  assert len(a)==len(b)==len(read('inputs.json'))
  matrix[key]=''.join(x if x==y else '?' for x,y in zip(a,b))
  unstable[key]=sum(x!=y for x,y in zip(a,b))
 save('matrix.json',matrix);save('unstable.json',unstable)
def score():
 from produce import bank
 tests=read('inputs.json');pred=read('pred.json');calls=read('calls.json');labels=list(bank())
 assert len(pred)==len(labels)==len(tests)
 assert all(token(t)==token(v) and [k,m]==p[:2] for t,p,(v,k,m,y) in zip(tests,pred,labels))
 gold=''.join(bit(y) for _,_,_,y in labels)
 matrix=read('matrix.json');py,rs=read('references.json')
 learn=''.join(bit(x[2]) for x in pred);basic=''.join(bit(x[3]) for x in pred)
 pair=''.join(a if a==b else '?' for a,b in zip(py,rs))
 rep={n:key for n,key in families()}
 # Exclude every transformed descendant of a training atom from the primary endpoint.
 def ident(k,p,x):
  def canon(z):
   if type(z)==float and z.is_integer():return int(z)
   if type(z)==list:return [canon(q) for q in z]
   if type(z)==dict:return {i:canon(q) for i,q in z.items()}
   return z
  return token(canon([k,p,x]))
 seen={ident(k,p,x) for k,p,x,_,_ in source()}|{ident('multipleOf',0.1,0.3),ident('required',['k'],{'k':None})}
 fresh=[]
 for s,x in tests:
  mode,a,z=unwrap(s,x);k,v=next(iter(a.items()));fresh.append(ident(k,v,z) not in seen)
 save('truth.json',dict(gold=gold,fresh=''.join(map(lambda x:str(int(x)),fresh))))
 rows=[];search=[];change=[];detail=[]
 for n,key in families():
  v=matrix[key]
  peer=''.join(vote([matrix[j][i] for name,j in rep.items() if name!=n]) for i in range(len(v)))
  three=''.join(vote([x,y,z]) for x,y,z in zip(py,rs,peer))
  methods={'Contrast':learn,'Basic':basic,'Python':py,'Rust':rs,'Agree':pair,'Peers':peer,'Ensemble':three}
  for m,a in methods.items():
   for subset in ['new','all','atom']:
    ids=[i for i in range(len(v)) if subset=='all' or (fresh[i] and (subset=='new' or pred[i][1]=='atom'))]
    valid=[i for i in ids if v[i]!='?']
    tp=[i for i in valid if v[i]!=gold[i] and a[i]==gold[i]]
    fp=[i for i in valid if v[i]==gold[i] and a[i] not in [gold[i],'?']]
    rows.append(dict(repo=n,version=key,method=m,subset=subset,total=len(ids),eligible=len(valid),wrong=sum(v[i]!=gold[i] for i in valid),unknown=sum(a[i]=='?' for i in valid),tp=len(tp),fp=len(fp),net=len(tp)-len(fp),groups=len(set(pred[i][0] for i in tp)),badgroups=len(set(pred[i][0] for i in fp))))
  for i in range(len(v)):
   if v[i] not in ['?',gold[i]] or (v[i]!='?' and learn[i]!=gold[i]):
    detail.append(dict(repo=n,version=key,idx=i,op=pred[i][0],context=pred[i][1],new=int(fresh[i]),out=v[i],truth=gold[i],learn=learn[i],peer=peer[i],python=py[i],rust=rs[i]))
  for m,seq in calls.items():
   for size in [8,16,32,64]:
    nets=[];tps=[];fps=[]
    for ids in (seq if m=='Random100' else [seq]):
     g=set();bad=set()
     for i in ids[:size]:
      if v[i]=='?' or learn[i] in [v[i],'?']:continue
      (g if learn[i]==gold[i] else bad).add(pred[i][0])
     tps.append(len(g));fps.append(len(bad));nets.append(len(g)-len(bad))
    search.append(dict(repo=n,version=key,method=m,budget=size,tp=statistics.mean(tps),fp=statistics.mean(fps),net=statistics.mean(nets)))
  prev=[j for name,j in families() if name==n];pos=prev.index(key)
  if pos:
   last=matrix[prev[pos-1]]
   for m,a in methods.items():
    ix=[i for i in range(len(v)) if fresh[i] and '?' not in (v[i],last[i]) and v[i]!=last[i]]
    change.append(dict(repo=n,version=key,method=m,transition=len(ix),fix=sum(v[i]==gold[i] for i in ix),correct=sum(a[i]==gold[i] for i in ix),incorrect=sum(a[i] not in [gold[i],'?'] for i in ix)))
 write('semantic',rows);write('budget',search);write('transitions',change)
 if detail:write('conflicts',detail)
 write('paired',compare([r for r in rows if r['subset']=='new'],'Contrast',list(methods)[1:],'net'))
 write('ranked',compare([r for r in search if r['budget']==16],'Contrast',list(calls)[1:],'net'))
if __name__=='__main__':
 for s in ['design','outputs']:check(s)
 collect();score();external()
