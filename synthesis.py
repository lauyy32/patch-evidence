"""Synthesize partial behavioral observations and compare implementations under common requirements."""
from patches import *
from induce import *
from routes import demands,routes
import builtins,symtable
def unresolved(s):
 root=symtable.symtable(s,'module','exec')
 def free(q):
  r={x.get_name() for x in q.get_symbols() if x.is_global() and x.is_referenced()}
  for child in q.get_children():r.update(free(child))
  return r
 return free(root)-set(dir(builtins))-{'__name__','__file__','__class__','__builtins__'}-{x.get_name() for x in root.get_symbols() if x.is_assigned() or x.is_imported()}
def names(s):return set(re.findall(r'[a-zA-Z_]\w{2,}',s.lower()))
def compare(x,y,items,mode='evidence'):
 signs=set()
 for t in items:
  if mode in ('evidence','strict'):
   if t['family'] in (('route','anchored','perturb') if mode=='strict' else ('route',)):continue
  elif mode!=t['family']:continue
  a,b=t['verdict'][x],t['verdict'][y]
  if a is not None and b is not None and a!=b:signs.add(1 if a else -1)
 return next(iter(signs)) if len(signs)==1 else 0
def changed(fn,base):
 return {k for k in base if k not in fn or ast.dump(fn[k])!=ast.dump(base[k])}
def branches(fn):
 if not fn:return {}
 # Single decision guards with a named downstream effect. No assumed truth of an oracle.
 tags=collections.defaultdict(list)
 for n in ast.walk(fn):
  if not isinstance(n,ast.If):continue
  for s in n.body:
   if isinstance(s,ast.Raise):sink='raise:'+name(s.exc)
   elif isinstance(s,ast.Return):sink='return:'+name(s.value)
   elif isinstance(s,ast.Expr) and isinstance(s.value,ast.Call):sink='call:'+ast.unparse(s.value.func)
   elif isinstance(s,ast.Assign) and len(s.targets)==1:sink='write:'+ast.unparse(s.targets[0])
   else:continue
   tags[sink].append(n)
 return {s:g[0] for s,g in tags.items() if len(g)==1}
def guard_cases(tests):
 # Local environment perturbation, not a proof that a public caller reaches it.
 keys=set();values=[None,False,True,0,1,-1,'','x',[],[1]]
 for n in tests:
  for t in ast.walk(n):
   if isinstance(t,ast.Name) and t.id not in ('self','cls','len','str','isinstance','int','list','tuple','bool','dict','float'):keys.add(t.id)
   if isinstance(t,ast.Attribute):keys.add(ast.unparse(t))
   if isinstance(t,ast.Constant) and type(t.value) in (int,str) and len(str(t.value))<30:values.append(t.value)
 if 0<len(keys)<=3:
  for v in values[:15]:
   for key in sorted(keys):yield {k:v if k==key else 1 for k in sorted(keys)}
def gate(n,d):
 try:return bool(expr(n,d))
 except errors:return None
def reference_calls(base,fn,delta):
 # Only non-starred same-module calls to a unique, unmodified Python function.
 claims=collections.defaultdict(list)
 for caller in sorted(delta):
  if caller not in fn:continue
  for n in ast.walk(fn[caller]):
   if not isinstance(n,ast.Call):continue
   if isinstance(n.func,ast.Name):k=n.func.id
   elif isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id in ('self','cls') and '.' in caller:
    k=caller.rpartition('.')[0]+'.'+n.func.attr
   else:continue
   if k not in base or k in delta or base[k].decorator_list:continue
   try:
    a,w=callshape(n);ok=compatible(base[k],a,w)
    if ok is not None:claims[caller,k].append([ok,n.lineno])
   except errors:pass
 return claims
def synthesize(src,issue,clients,candidates):
 tree=ast.parse(src);base=funcs(tree);oblig=infer(tree,issue,clients);prev=unresolved(src)
 demand=demands(issue,base,clients)
 impl=[];delta=[];record=[];div=[];entries=[];stats=collections.Counter()
 for key,s,size in candidates:
  f=funcs(ast.parse(s));impl.append(f);delta.append(changed(f,base))
  try:missing=sorted(unresolved(s)-prev)
  except SyntaxError:missing=None
  overlap=len(names(issue)&(names(s)-names(src)))
  record.append(dict(key=key,size=size,missing=missing,overlap=overlap))
 relevant=sorted(set.union(*delta))
 def add(family,k,r,verdict):
  entries.append(dict(family=family,function=k,ref=r,verdict=verdict))
 for k in relevant:
  variants=[t.get(k) for t in impl]
  entries.extend(routes(demand,k,base,variants))
  for r in oblig.get(k,[]):
   b=satisfy(r,base[k])
   if b is None or b!=(r['origin']!='issue'):continue
   bits=[satisfy(r,f) if r.get('caller') not in ds else None for f,ds in zip(variants,delta)]
   family='example' if r['kind']=='example' else 'interface' if r['kind'] in ('bind','requested') else 'output'
   add(family,k,r,bits)
  # Perturb execution inputs. The computed outcome may differ even without a deciding contract.
  for a,w in frontier(variants+[base[k]]):
   r=[observe(t,a,w) for t in variants];v=[t[0] for t in r]
   stats['trials']+=1
   if sum(x is not None for x in v)>1:stats['replayed']+=1
   if len(set(v)-{None})>1:
    div.append(dict(kind='return',target=k,args=a,observed=v,paths=[x[1] for x in r]));break
  bags=[branches(t) for t in variants];original=branches(base[k])
  for sink,old in sorted(original.items()):
   ts=[b.get(sink) for b in bags]
   if len({ast.dump(t.test) for t in ts if t})<2:continue
   for env in guard_cases([t.test for t in ts if t]):
    bits=[gate(t.test,env) if t else None for t in ts]
    if len(set(bits)-{None})<2:continue
    div.append(dict(kind='guard',target=k,sink=sink,env=env,observed=bits,lines=[t.lineno if t else None for t in ts]));break
  # Candidate-independent default: check old callers' literal invocations for preserved interface.
  stats['modified_functions']+=1
 claims=[reference_calls(base,t,d) for t,d in zip(impl,delta)]
 before=reference_calls(base,base,set(relevant))
 for caller,k in sorted(set().union(*(set(t) for t in claims))):
  if k in relevant:continue
  orig=before.get((caller,k),[])
  if not orig or not all(a for a,b in orig):continue
  values=[]
  for q,d in zip(claims,delta):
   pairs=q.get((caller,k),[]) if caller in d else orig
   values.append(all(a for a,b in pairs) if pairs else None)
  add('interface',caller,dict(kind='outgoing',origin='callee',callee=k,line=base[k].lineno),values)
 stats['induced']=sum(map(len,oblig.values()));stats['clients']=len(clients)
 return dict(candidates=record,evidence=entries,divergences=div,counts=stats)
def run():
 data=read(L/'inputs.json');out={};cnt=collections.Counter()
 for i,d in data.items():
  p=project(i,d,cnt)
  if not p:continue
  f,src,cs=p
  clients=[(t.relative_to(L/'clients'/i).as_posix(),t.read_text(encoding='utf8',errors='replace')) for t in sorted((L/'clients'/i).rglob('*.py'))]
  out[i]=dict(path=f,repo=d['repo'],**synthesize(src,d['issue'],clients,cs))
 save(L/'predictions.json',out);save(L/'exclusions.json',dict(counts=cnt,ids=sorted(set(data)-set(out))))
 print('projected tasks',len(out),'digest',digest(L/'predictions.json'))
if __name__=='__main__':run()
