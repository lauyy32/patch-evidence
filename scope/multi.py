"""External cohort, deterministic leave-one-content-out. No label downloads until the second lock."""
from multi_get import inputs
from observe import *
from grade import write,read,sha
from collections import defaultdict
def build():
 import pyarrow.parquet as pq
 ex=set(P('prior.txt').read_text().splitlines())|{r['repo'] for r in read('cohort.csv')}
 org=defaultdict(dict)
 for f in sorted(inputs):
  if not f.endswith('preds.json'):continue
  a=json.loads((P('multi_raw')/f).read_bytes())
  if type(a)==list:a={v['instance_id']:v for v in a}
  for k,v in a.items():
   patch=v['model_patch'] or ''
   if patch.strip():org[k][f]=patch
 rows=[]
 for file in sorted(P('multi_raw').glob('*.parquet')):
  for t in pq.read_table(file,columns=['repo','instance_id','problem_statement','patch']).to_pylist():
   k=t['instance_id'];repo=t['repo'].lower();key=h(k)[:16]
   r=dict(key=key,repo=repo,task=k,language=file.stem,status='use',n=0)
   rows.append(r)
   if repo in ex or repo.split('/')[-1] in {'luxon','jackson-databind','hackbrowserdata','jwt','oauth2-proxy','crowdsec','better-auth','spring-security','keycloak','go-ethereum','metamask-mobile','lodestar','besu','web3j'}:r['status']='excluded';continue
   if re.search(r'(?i)\b(?:CVE-\d|vulnerabilit\w+|exploit|XSS|SSRF|remote code execution|path traversal|bypass authentication|injection attack)\b',t['problem_statement']):r['status']='excluded';continue
   by={}
   for f,p in org[k].items():
    uid=h(p)
    if uid not in by:by[uid]=[p,[]]
    if f.replace('/preds.json','/results.json') in inputs:by[uid][1].append(f)
   r['n']=sum(bool(v[1]) for v in by.values())
   if not r['n']:r['status']='empty';continue
   dump(P('multi')/key,[t['problem_statement'],t['patch'],by])
 write('multi_cohort.csv',rows)
def process(t):
 stage,r=t;k=r['key']
 issue,reference,by=load(P('multi')/k)
 issue=re.split(r'(?i)(?:Requirements|New interfaces introduced):',issue)[0].replace('\\n','\n')
 d=read_patch(reference)
 x={u:read_patch(z[0]) for u,z in by.items()}
 plans={};out={}
 for u,(p,src) in by.items():
  if not src:continue
  assert u==h(p)
  q=dict(issue=issue,donors={uid:z[0] for uid,z in by.items() if uid!=u})
  a=donors(q);rul=infer(q,a);g=prepare(q,a,d);s=prepare(q,a,dict(facts=set()))
  plans[u]=[digest(q),digest(rul),digest(list(g.items())),digest(list(s.items())),len(a),sum(z[-1] for z in rul)]
  if stage=='plan':continue
  fs,v,n=features(q,a,rul,d,x[u])
  fs.extend([[0]*3,contrast(g,x[u]),contrast(s,x[u])])
  sim=int(any(z['code']==x[u]['code'] and z['lines']==x[u]['lines'] for z in a))
  out[u]=[fs,v,n,sim,[]]
 if stage=='plan':
  dump(P('other/plans')/k,plans)
  return dict(key=k,n=len(plans),active=sum(b[-1]>0 for b in plans.values()),sha=digest(plans))
 assert load(P('other/plans')/k)==plans
 dump(P('other/observed')/k,out)
 return dict(key=k,n=len(out),sha=digest(out))
def run(stage):
 rr=[r for r in read('multi_cohort.csv') if r['status']=='use']
 with ProcessPoolExecutor(max_workers=4) as ex:res=list(ex.map(process,[(stage,r) for r in rr]))
 write('multi_'+stage+'.csv',res)
 print(stage,len(rr),len({r['repo'] for r in rr}),sum(r['n'] for r in res),sum(r.get('active',0) for r in res),flush=True)
 if stage=='plan':return
 import learn
 learn.cohort=lambda g:rr if g=='other' else cohort(g)
 learn.arms={m:learn.arms[m] for m in ('peer','select','loose','gold','joint','freq','full','vote','blind')}
 # learn.run has a literal matrix('test'). Redirect only that input to the external measurements.
 original=learn.matrix
 learn.matrix=lambda g:original('other' if g=='test' else g)
 learn.run('other')
 assert {(r['key'],r['uid']) for r in read('other_pred.csv')}=={(r['key'],u) for r in rr for u in load(P('other/plans')/r['key'])}
 assert len(read('other_pred.csv'))==sum(r['n'] for r in res)
 P('multi.lock').write_text(json.dumps({p:sha(p) for p in ['multi_get.py','multi.py','multi_sources.json','multi_cohort.csv','multi_plan.csv','multi_observe.csv','other_pred.csv','EXTERNAL.md','pred.lock','multi_grade.py']},sort_keys=True,indent=2)+'\n')
if __name__=='__main__':
 if sys.argv[1]=='build':build()
 else:run(sys.argv[1])
