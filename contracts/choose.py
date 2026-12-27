from infer import *
import random
def token(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def digest(x):return hashlib.sha256(token(x).encode()).hexdigest()
def unwrap(s,x):
 if 'not' in s:return 'neg',s['not'],x
 if 'oneOf' in s:return 'exclusive',s['oneOf'][1],x
 if 'allOf' in s:return 'and',s['allOf'][1],x
 if 'properties' in s:return 'property',s['properties']['q'],x['q']
 if 'items' in s:return 'array',s['items'],x[0]
 return 'atom',s,x
def features(u):
 if type(u)==str:return ['ascii' if u.isascii() else 'unicode','length'+str(len(u))]
 if type(u)==list:return ['array'+str(len(u))]+[a for v in u for a in features(v)]
 if type(u)==dict:return ['object'+str(len(u))]+[a for v in u.values() for a in features(v)]
 if type(u) in [float,int]:return ['whole' if u==int(u) else 'fraction','sign'+str((u>0)-(u<0))]
 return [str(u)]
def select():
 model=train();basic=train(False);cases=read('inputs.json');info=[];risk={};prior=[]
 for ix,(s,x) in enumerate(cases):
  mode,a,z=unwrap(s,x);k,p=next(iter(a.items()))
  y,wrong=infer(model,k,p,z)
  assert y is not None
  labels=set(wrong)
  for w,v in wrong.items():risk[w]=1/(1+v*model[k]['samples'])
  syntax={k,mode,k+'/'+mode,typ(z),k+'/'+typ(z)}|set(features(p)+features(z))
  q=(isinstance(z,str) and not z.isascii()) or (k=='multipleOf' and type(z)==float) or (type(z)==list and len(z)>1) or (k=='required' and type(z)==dict and any(not t for t in z.values())) or (typ(p)=='number' and (z==p or (isinstance(z,(str,list,dict)) and len(z)==p)))
  tie=digest([1547,s,x])
  # Short, direct checks break semantic ties.
  info.append((labels,syntax,mode,k,tie,len(token([s,x])),q))
  prior.append([k,mode,int(eval_schema(model,s,x)),eval_schema(basic,s,x),sorted(labels)])
 def greedy(name):
  idx=set(range(len(info)));used=Counter();pick=[]
  def score(i):
   labs,features,m,k,h,c,b=info[i]
   if name=='Syntax':return (-len(features-used.keys()),h)
   if name=='Boundary':return (not b,used[k],m!='atom',h)
   if name=='MutCover':return (-len(labs-used.keys()),m!='atom',c,h)
   if name=='NearOnly':return (-sum(risk[w] for w in sorted(labs)),m!='atom',c,h)
   if name=='Unweighted':return (-sum(1/(1+used[w])**2 for w in sorted(labs)),m!='atom',c,h)
   return (-sum(risk[w]/(1+used[w])**2 for w in sorted(labs)),m!='atom',c,h)
  for j in range(64):
   i=min(idx,key=score);idx.remove(i);pick.append(i)
   used.update([info[i][3]] if name=='Boundary' else info[i][1 if name=='Syntax' else 0])
  return pick
 plans={n:greedy(n) for n in ['Contrast','MutCover','Syntax','Boundary','NearOnly','Unweighted']}
 plans['Shuffle']=sorted(range(len(info)),key=lambda i:info[i][4])[:64]
 plans['Raw']=[i for i in sorted(range(len(info)),key=lambda i:info[i][4]) if info[i][2]=='atom'][:64]
 plans['Random100']=[random.Random(15000+j).sample(range(len(info)),64) for j in range(100)]
 save('calls.json',plans);save('pred.json',prior)
 # Input-only projection from the external report, with no labels or implementation responses.
 def canonical(v):
  if type(v)==float and int(v)==v:return int(v)
  if type(v)==list:return [canonical(i) for i in v]
  if type(v)==dict:return {k:canonical(t) for k,t in v.items()}
  return v
 anchors={token(canonical([{k:p},x])) for k,p,x,_,_ in source()}
 anchors.update([token([{'multipleOf':0.1},0.3]),token([{'required':['k']},{'k':None}])])
 tests=[]
 for line in Path('sealed.json').read_bytes().splitlines():
  r=json.loads(line)
  if 'case' not in r:continue
  s=r['case']['schema']
  for j,t in enumerate(r['case']['tests']):
   x=t['instance']
   bare={k:v for k,v in s.items() if k!='$schema'} if type(s)==dict else s
   tests.append([r['seq'],j,eval_schema(model,s,x),eval_schema(basic,s,x),token(canonical([bare,x])) in anchors])
 save('outside.json',tests)
 print(len(info),len(tests),sum(v[2]!=None for v in tests),sum(v[2]!=None and not v[-1] for v in tests))
 for n,p in list(plans.items())[:-1]:print(n,[prior[i][0] for i in p[:12]])
if __name__=='__main__':select()
