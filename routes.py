"""Infer which inputs must matter, then look for a route to a downstream effect.
The route is an over-approximation; it cannot certify the value of the effect.
"""
from induce import *
def tokens(n):
 r=set()
 for t in ast.walk(n):
  if isinstance(t,ast.Name) and isinstance(t.ctx,ast.Load):r.add(t.id)
  elif isinstance(t,ast.Attribute) and isinstance(t.ctx,ast.Load):r.add(t.attr)
  elif isinstance(t,ast.Subscript) and isinstance(t.slice,ast.Constant) and type(t.slice.value)==str:r.add(t.slice.value)
  elif isinstance(t,ast.Call) and getattr(t.func,'attr','') in ('get','pop','setdefault') and t.args and isinstance(t.args[0],ast.Constant) and type(t.args[0].value)==str:r.add(t.args[0].value)
 return r
def effects(f):
 if not f:return {}
 links=collections.defaultdict(set);obs=[]
 def walk(body,control):
  for t in body:
   if isinstance(t,(ast.If,ast.For,ast.While)):
    g=control|tokens(t.iter if isinstance(t,ast.For) else t.test)
    if isinstance(t,ast.For):
     for a in ast.walk(t.target):
      if isinstance(a,ast.Name):links[a.id]|=g
    walk(t.body,g);walk(t.orelse,g);continue
   if isinstance(t,ast.Try):
    for b in [t.body,t.orelse,t.finalbody]+[h.body for h in t.handlers]:walk(b,control)
    continue
   if isinstance(t,ast.With):walk(t.body,control);continue
   if isinstance(t,(ast.Assign,ast.AnnAssign,ast.AugAssign)):
    if not t.value:continue
    d=tokens(t.value)|control
    for dest in (t.targets if isinstance(t,ast.Assign) else [t.target]):
     if isinstance(dest,(ast.Attribute,ast.Subscript)):obs.append(('write',t.lineno,d))
     for a in ast.walk(dest):
      if isinstance(a,ast.Name) and isinstance(a.ctx,ast.Store):links[a.id]|=d
   if isinstance(t,(ast.Return,ast.Raise)):obs.append((type(t).__name__,t.lineno,control|tokens(t)))
   if isinstance(t,(ast.Return,ast.Raise,ast.Assign,ast.Expr,ast.AnnAssign)):
    for n in ast.walk(t):
     if isinstance(n,ast.Call):
      for v in n.args+[kw.value for kw in n.keywords]:
       obs.append(('argument:'+name(n),t.lineno,control|tokens(v)))
     if isinstance(n,ast.Yield):obs.append(('yield',t.lineno,control|tokens(n)))
 walk(f.body,set())
 out={}
 for tag,line,keys in obs:
  work=list(keys);seen=set()
  while work:
   x=work.pop()
   if x in seen:continue
   seen.add(x);out.setdefault(x,(tag,line))
   work.extend(links.get(x,()))
 return out
def demands(issue,base,clients):
 # Name extraction is fixed before looking at edits. A mere issue word does not suffice.
 demand=collections.defaultdict(dict);contexts=collections.defaultdict(set)
 args=collections.defaultdict(set)
 for k,f in base.items():
  for v in f.args.args+f.args.kwonlyargs+f.args.posonlyargs:args[v.arg].add(k)
  if f.args.kwarg:args[f.args.kwarg.arg].add(k)
 documented=collections.defaultdict(set)
 for file,s in clients:
  for m in re.finditer(r'\b([A-Za-z_]\w*)\s*=(?!=)\s*([^\s,)]+)',s):
   if m[1] in args:documented[m[1]].add(m[2][:30])
 vague={'return','value','name','data','args','kwargs','self','type','options','None','True','False','class','object','error','test','default','list','dict','len','str','string','format','file','input','result','output','from','with','this','that','when','should','would','have','will','does','call','method','model','example','other','function','code','expected','actual'}
 roles=collections.defaultdict(set);lines={}
 for j,l in enumerate(issue.splitlines(),1):
  for rg,role in [(r'\b([A-Za-z_]\w{2,})\s*=(?!=)','keyword'),(r'[\x60\'"]([A-Za-z_]\w{2,})[\x60\'"]','quoted'),(r'\.([A-Za-z_]\w{2,})\b','attribute')]:
   for m in re.finditer(rg,l):
    term=m[1]
    if term in vague:continue
    roles[term].add(role);lines[term]=j
    if re.search(r'ignor|respect|support|should|expect|option|parameter|doesn.t work|has no effect|when |if |setting|passing|provided|argument',l,re.I):roles[term].add('goal')
 counts=collections.Counter(re.findall(r'\b[A-Za-z_]\w*\b',issue))
 for k,f in base.items():
  own={t.arg for t in f.args.args+f.args.posonlyargs+f.args.kwonlyargs}
  old=tokens(f);doc=ast.get_docstring(f) or ''
  for term,r in roles.items():
   if not (term in own or term in old or term in doc or (f.name in issue and 'keyword' in r)):continue
   if 'keyword' not in r and 'goal' not in r and counts[term]<2:continue
   if term==f.name:continue
   corroborated=term in own and ('goal' in r or len(documented[term])>=2)
   demand[k][term]=dict(kind='relevance',origin='issue',line=lines[term],term=term,roles=sorted(r),formal=term in own,historical_values=len(documented[term]),corroborated=corroborated)
 return demand
def differential(f,key):
 if not f:return None
 try:
  s=sig(f);need(key in s.parameters)
  p=s.parameters[key];need(p.kind in (P.POSITIONAL_OR_KEYWORD,P.KEYWORD_ONLY))
  kw={k:0 for k,v in s.parameters.items() if v.default is P.empty and v.kind in (P.POSITIONAL_OR_KEYWORD,P.KEYWORD_ONLY)}
  z=[]
  for value in [None,False,True,0,1,-1,'','v',[],[1]]:
   r,_=observe(f,[],{**kw,key:value});z.append(r)
  return z
 except errors:return None
def routes(demand,k,base,variants):
 es=[effects(f) for f in variants];out=[]
 for term,r in demand.get(k,{}).items():
  values=[term in e if f else None for f,e in zip(variants,es)]
  hits=[e.get(term) for e in es]
  out.append(dict(family='route',function=k,ref=r,verdict=values,sinks=hits))
  if not r['corroborated']:continue
  out.append(dict(family='anchored',function=k,ref=r,verdict=values,sinks=hits))
  z=[differential(f,term) for f in variants]
  for a,b in itertools.combinations(range(10),2):
   y=[None if not t or t[a] is None or t[b] is None else t[a]!=t[b] for t in z]
   if True in y and False in y:
    out.append(dict(family='perturb',function=k,ref=dict(r,contrast=[a,b]),verdict=y,outputs=[[t[a],t[b]] if t else None for t in z]));break
 return out
