from multi import *
from grade import *
def tag():
 for p,v in json.loads(P('multi.lock').read_bytes()).items():assert sha(p)==v,p
 src={}
 for f in sorted(inputs):
  if not f.endswith('results.json'):continue
  obj=json.loads((P('multi_raw')/f).read_bytes())
  good=set(obj.get('resolved_ids',obj.get('success_ids',[])))
  bad=set(obj.get('unresolved_ids',obj.get('failure_ids',[])))
  missing=set().union(*(obj.get(k,[]) for k in ('error_ids','empty_patch_ids','incomplete_ids')))
  assert good|bad,(f,list(obj)[:10])
  src[f.replace('/results','/preds')]={i:int(i in good) for i in (good^bad)-missing}
 reg={r['key']:r for r in read('multi_cohort.csv')}
 rows=[]
 for k,r in reg.items():
  if r['status']!='use':continue
  for u,(p,files) in load_raw(P('multi')/k)[2].items():
   if not files:continue
   labels={src[f][r['task']] for f in files if r['task'] in src[f]}
   rows.append(dict(key=k,uid=u,answer=next(iter(labels)) if len(labels)==1 else ('conflict' if labels else 'unknown')))
 write('other_answers.csv',rows)
def load_raw(path):
 with gzip.open(path,'rt',encoding='utf8') as f:return json.load(f)
def score():
 for p,v in json.loads(P('multi.lock').read_bytes()).items():assert sha(p)==v,p
 reg={r['key']:dict(r,source=r['language']) for r in read('multi_cohort.csv')}
 labs={(r['key'],r['uid']):r['answer'] for r in read('other_answers.csv')}
 data=defaultdict(list)
 for r in read('other_pred.csv'):
  k=r['key'];u=r['uid'];y=labs.pop((k,u))
  if y not in ('0','1'):continue
  p={m:float(r[m]) for m in list(r)[9:]};p.update(accept=1.,deny=0.)
  data[k].append((u,int(y),p,int(r['clone']),int(r['applicable'])))
 assert not labs
 print(Counter(x['answer'] for x in read('other_answers.csv')),len(data),len({reg[k]['repo'] for k in data}),sum(r[4]>0 for b in data.values() for r in b))
 totals=[dict(method=m,**aggregate([metric(b,m) for b in data.values()])) for m in p]
 write('other_summary.csv',totals)
 effects=[paired(data,reg,data,a,b) for a,b in [('select','peer'),('joint','gold'),('select','loose'),('joint','freq'),('blind','vote'),('full','freq')]]
 write('other_effects.csv',effects)
if __name__=='__main__':
 if sys.argv[1:]==['reveal']:tag()
 score()
