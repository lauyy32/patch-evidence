"""Follow-up registered after the first evaluation. No access to expected or target outputs while predicting."""
from grade import *
drafts=['draft2019-09','draft6','draft4','draft3']
model=read('model.json')
def key(s,x):
 def norm(v):
  if type(v)==float and v.is_integer():return int(v)
  if type(v)==list:return list(map(norm,v))
  if type(v)==dict:return {k:norm(t) for k,t in v.items()}
  return v
 if type(s)==dict:s={k:p for k,p in s.items() if k!='$schema'}
 return digest(norm([s,x]))
def query(d):
 with open(d+'.json','rb') as f:
  uri=json.loads(next(f))['dialect']
  for r in map(json.loads,f):
   if 'case' in r:
    c=r['case']
    for j,t in enumerate(c['tests']):yield r['seq'],j,c['schema'],t['instance'],uri,c.get('registry',{})
def judge(s,x,d,uri,registry,partial,enabled=True):
 if type(s)==bool:return s if d not in ('draft3','draft4') else None
 if type(s)!=dict or '$ref' in s or '$recursiveRef' in s or '$dynamicRef' in s:return None
 if s.get('$schema',uri).rstrip('#')!=uri.rstrip('#'):
  # Only a declared, resolvable vocabulary may turn assertions off.
  ref=registry.get(s['$schema'],{})
  voc=ref.get('$vocabulary')
  if not voc or d not in ('draft2019-09','sealed'):return None
  base=uri.rsplit('/',1)[0]+'/vocab/'
  if not voc.get(base+'applicator') or not set(voc)<={base+k for k in ['applicator','core','meta-data','validation','format','format-annotation','content','unevaluated']}:return None
  enabled=base+'validation' in voc
 def rec(c,u):return judge(c,u,d,uri,registry,partial,enabled)
 def combine(a,mode='allOf'):
  if None not in a:return {'allOf':all(a),'anyOf':any(a),'oneOf':sum(a)==1}[mode]
  if partial:
   if mode=='allOf' and False in a:return False
   if mode=='anyOf' and True in a:return True
   if mode=='oneOf' and a.count(True)>1:return False
  return None
 vals=[]
 for k,p in s.items():
  if k in ('$schema','title','description','examples','default','$comment','$id'):continue
  if k in ('exclusiveMaximum','exclusiveMinimum') and d in ['draft3','draft4']:return None
  if k in model:
   if not enabled:continue
   if d in ['draft3','draft4'] and k in ('type','const'):return None
   if d=='draft3' and k not in ('minItems','maxItems','maxLength','minLength','enum','uniqueItems','maximum','minimum'):return None
   v=infer(model,k,p,x)[0]
  elif k in ('allOf','anyOf','oneOf') and d!='draft3':v=combine([rec(c,x) for c in p],k)
  elif k=='not' and d!='draft3':
   q=rec(p,x);v=None if q==None else not q
  elif k=='properties' and d!='draft3':v=combine([rec(c,x[j]) for j,c in p.items() if type(x)==dict and j in x])
  elif k=='items' and 'prefixItems' not in s and type(p)!=list:v=combine([rec(p,i) for i in x] if type(x)==list else [])
  else:v=None
  vals.append(v)
 return combine(vals)
def forecast():
 observed={key(s,x) for d in ['draft7','sealed'] for _,_,s,x,*_ in query(d)}
 observed.update(key(s,x) for s,x in read('inputs.json'))
 observed.update([key({'multipleOf':0.1},0.3),key({'required':['k']},{'k':None})])
 out=[]
 for d in drafts:
  for seq,j,s,x,uri,reg in query(d):
   k=key(s,x)
   try:b=bit(eval_schema(model,s,x))
   except (AttributeError,TypeError,ValueError,KeyError,ZeroDivisionError):b='?'
   out.append(dict(draft=d,seq=seq,j=j,key=k,new=int(k not in observed),plain=b,scope=bit(judge(s,x,d,uri,reg,False)),partial=bit(judge(s,x,d,uri,reg,True))))
 write('forecasts',out)
 save('follow.lock',{p:sha(p) for p in ['scope.py','FOLLOW.md','design.lock','outputs.lock','forecasts.csv']+[d+'.json' for d in drafts]})
 print(sha('follow.lock'),len(out))
def reveal():
 check('follow');gold={(d,r['seq'],j):bit(t['valid']) for d in drafts for r in map(json.loads,Path(d+'.json').read_bytes().splitlines()) if 'case' in r for j,t in enumerate(r['case']['tests'])}
 with open('forecasts.csv',encoding='utf8') as f:out=list(csv.DictReader(f))
 assert len(gold)==len(out)
 for r in out:r['gold']=gold[r['draft'],int(r['seq']),int(r['j'])]
 write('follow',out)
if __name__=='__main__':
 if sys.argv[1]=='freeze':
  assert not Path('follow.lock').exists();forecast()
 else:reveal()
