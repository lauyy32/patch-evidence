"""Finite semantics synthesis. No target execution; vote only when the version space is unanimous."""
from execute import *
from collections import Counter,defaultdict
import operator,math,itertools
from decimal import Decimal
from fractions import Fraction
def typ(x):return {str:'string',int:'number',float:'number',list:'array',dict:'object',bool:'boolean',type(None):'null'}[type(x)]
def num(x):return Fraction(str(x))
def eq(a,b,r):
 if r=='host':return a==b
 if r=='printed':return json.dumps(a)==json.dumps(b)
 if r=='text':return str(a)==str(b)
 if typ(a)!=typ(b):return False
 if type(a)==list:return len(a)==len(b) and all(eq(i,j,r) for i,j in zip(a,b))
 if type(a)==dict:return a.keys()==b.keys() and all(eq(a[i],b[i],r) for i in a)
 return a==b
ops={'lt':operator.lt,'le':operator.le,'eq':operator.eq,'gt':operator.gt,'ge':operator.ge,'ne':operator.ne}
scope={'number':'minimum maximum exclusiveMinimum exclusiveMaximum multipleOf','array':'minItems maxItems uniqueItems','object':'minProperties maxProperties required','string':'minLength maxLength'}
guards={k:t for t,l in scope.items() for k in l.split()}
def candidates(k):
 if k in ('const','enum','uniqueItems'):alts=['deep','host','text','printed']
 elif k=='multipleOf':alts=['exact','quot','mod','eps','rounded','strict_positive']
 elif k=='type':alts=['math','native','bool_num','all_num','first']
 elif k=='required':alts=['all','any','truth','non_null']
 elif k in guards:alts=[a+'_'+b for a in (['point','unit','byte'] if guards[k]=='string' else ['size']) for b in ops]
 else:return []
 return [(r,g) for r in alts for g in (['pass','fail'] if k in guards else ['pass'])]+[('always','pass'),('never','pass')]
def atom(k,p,x,h):
 r,g=h
 if r in ('always','never'):return r=='always'
 if k in guards and typ(x)!=guards[k]:return g=='pass'
 if k=='type':
  def is_a(t):
   if t=='integer':return (typ(x)=='number' and (r=='all_num' or (type(x)==int if r=='native' else int(x)==x))) or (r=='bool_num' and type(x)==bool)
   return typ(x)==t or (r=='bool_num' and type(x)==bool and t=='number')
  a=p if type(p)==list else [p]
  return any(is_a(t) for t in (a[:1] if r=='first' else a))
 if k=='const':return eq(p,x,r)
 if k=='enum':return any(eq(y,x,r) for y in p)
 if k=='uniqueItems':return not p or all(not eq(i,j,r) for i,j in itertools.combinations(x,2))
 if k=='required':
  if r=='any':return not p or any(i in x for i in p)
  if r=='truth':return all(bool(x.get(i)) for i in p)
  if r=='non_null':return all(x.get(i)!=None for i in p)
  return all(i in x for i in p)
 if k=='multipleOf':
  if r=='exact':return (num(x)/num(p)).denominator==1
  if r=='strict_positive':return x>0 and (num(x)/num(p)).denominator==1
  if r=='mod':return x%p==0
  q=x/p
  if not math.isfinite(q):return False
  return abs(q-round(q))<={'quot':0,'eps':1e-10,'rounded':1e-6}[r]
 measure,cmp=r.split('_')
 if typ(x)=='number':v=x
 elif measure=='unit':v=len(x.encode('utf-16-le'))//2
 elif measure=='byte':v=len(x.encode('utf8'))
 else:v=len(x)
 return ops[cmp](v,p)
def source():
 for row in map(json.loads,Path('draft7.json').read_bytes().splitlines()):
  if 'case' not in row:continue
  c=row['case'];s=c['schema']
  if type(s)!=dict or len(s)!=1:continue
  k,p=next(iter(s.items()))
  if candidates(k):
   for j,t in enumerate(c['tests']):yield k,p,t['instance'],t['valid'],str(row['seq'])+'.'+str(j)
def train(extra=True):
 sets=defaultdict(list)
 for k,p,x,y,i in source():sets[k].append((p,x,y,i))
 if extra:
  sets['required'].append((['k'],{'k':None},True,'presence'))
  sets['multipleOf'].append((0.1,0.3,True,'decimal'))
 model={}
 for k,tests in sorted(sets.items()):
  rows=[]
  for h in candidates(k):
   misses=[i for p,x,y,i in tests if atom(k,p,x,h)!=y]
   rows.append([h,misses])
  assert any(not v for _,v in rows),k
  model[k]=dict(samples=len(tests),rules=rows)
 return model
def infer(model,k,p,x):
 if k not in model:return None,{}
 scores=set();outputs=[]
 for h,err in model[k]['rules']:
  z=atom(k,p,x,h)
  if not err:scores.add(z)
  else:outputs.append((h,err,z))
 if len(scores)!=1:return None,{}
 y=scores.pop()
 return y,{k+':'+'.'.join(h):len(err)/model[k]['samples'] for h,err,z in outputs if z!=y}
def eval_schema(model,s,x):
 if type(s)==bool:return s
 vals=[]
 for k,p in s.items():
  if k in ('title','description','$schema','$comment','$id','default','examples'):continue
  if k in model:v=infer(model,k,p,x)[0]
  elif k in ['anyOf','oneOf','allOf']:
   a=[eval_schema(model,c,x) for c in p]
   if None in a:return None
   v={'anyOf':any(a),'allOf':all(a),'oneOf':sum(a)==1}[k]
  elif k=='not':
   a=eval_schema(model,p,x);v=None if a==None else not a
  elif k=='items' and 'prefixItems' not in s:
   a=[eval_schema(model,p,t) for t in x] if type(x)==list else []
   v=None if None in a else all(a)
  elif k=='properties':
   a=[eval_schema(model,c,x[q]) for q,c in p.items() if type(x)==dict and q in x]
   v=None if None in a else all(a)
  else:return None
  vals.append(v)
 return None if None in vals else all(vals)
if __name__=='__main__':
 model=train();save('model.json',model)
 for k,v in model.items():print(k,v['samples'],[h for h,e in v['rules'] if not e])
