"""Derive contracts from the original source, issue and historical clients."""
from finite import *
import collections,re,doctest
def funcs(tree):
 out={}
 def scan(n,pre=''):
  for f in n.body:
   if isinstance(f,ast.ClassDef):scan(f,pre+f.name+'.')
   if isinstance(f,ast.FunctionDef):
    k=pre+f.name;out[k]=f if k not in out else None
 scan(tree);return {k:f for k,f in out.items() if f}
def name(c):
 if isinstance(c,ast.Call):return getattr(c.func,'attr',getattr(c.func,'id',''))
 return ''
def example(n):
 if isinstance(n,ast.Assert):n=n.test
 if isinstance(n,ast.Expr):n=n.value
 if isinstance(n,ast.Compare) and len(n.ops)==1 and isinstance(n.ops[0],(ast.Eq,ast.Is)):a,b=n.left,n.comparators[0]
 elif name(n) in ('assertEqual','assertIs','assert_equal') and len(n.args)>=2:a,b=n.args[:2]
 else:raise Unknown
 if isinstance(b,ast.Call):a,b=b,a
 need(isinstance(a,ast.Call));return a,literal(b)
def callshape(c):
 need(not any(isinstance(v,ast.Starred) for v in c.args) and all(v.arg for v in c.keywords))
 return len(c.args),[v.arg for v in c.keywords]
def compatible(f,n,keys):
 if not f:return None
 try:sg=sig(f)
 except errors:return None
 try:sg.bind(*([None]*n),**dict.fromkeys(keys));return True
 except TypeError:return False
def infer(tree,issue,clients):
 refs=funcs(tree);out=collections.defaultdict(list);names=collections.defaultdict(list)
 for k in refs:names[k.split('.')[-1]].append(k)
 def key(c):
  n=name(c)
  if len(names.get(n,[]))==1 and not (n.startswith('__') or n in 'get set copy update append pop open read write items values keys format join split'.split()):return names[n][0]
 def add(k,kind,origin,line,**x):
  v=dict(kind=kind,origin=origin,line=line,**x)
  if k and len(out[k])<220 and v not in out[k]:out[k].append(v)
 def concrete(c,b,origin,line):
  k=key(c)
  if not k:return
  callshape(c);a=[literal(v) for v in c.args];w={v.arg:literal(v.value) for v in c.keywords}
  old,_=observe(refs[k],a,w);expected=norm(b)
  if old is None or (old==expected)==(origin=='issue'):return
  add(k,'example',origin,line,args=a,kwargs=w,expected=expected)
 def assertions(n,origin,line):
  try:c,b=example(n);concrete(c,b,origin,line)
  except errors:pass
 for j,l in enumerate(issue.splitlines(),1):
  if 'assert' not in l:continue
  try:assertions(ast.parse(l.strip().strip(chr(96))).body[0],'issue',j)
  except errors+(SyntaxError,):pass
 for file,txt in clients:
  try:client=ast.parse(txt)
  except SyntaxError:continue
  for n in ast.walk(client):
   if isinstance(n,ast.Assert) or name(n) in ('assertEqual','assertIs','assert_equal'):assertions(n,file,n.lineno)
   if not isinstance(n,ast.Call) or not n.keywords:continue
   k=key(n)
   if not k:continue
   try:
    a,w=callshape(n)
    if compatible(refs[k],a,w):add(k,'bind',file,n.lineno,n=a,keys=w)
   except errors:pass
 for caller,f in refs.items():
  doc=ast.get_docstring(f,clean=False)
  if doc and '>>>' in doc:
   try:examples=doctest.DocTestParser().get_examples(doc)
   except errors:examples=[]
   for z in examples:
    try:
     t=ast.parse(z.source).body[0].value;b=literal(ast.parse(z.want.strip(),mode='eval').body)
     if isinstance(t,ast.Call):concrete(t,b,'doctest',f.body[0].lineno+z.lineno)
    except errors+(SyntaxError,):pass
  n=f.name
  typ={'__str__':'str','__repr__':'str','__len__':'int','__bool__':'bool','__hash__':'int','__bytes__':'bytes','__int__':'int','__float__':'float'}.get(n,ast.unparse(f.returns) if f.returns else '')
  if typ in ('int','str','list','tuple','dict','bool','bytes','float'):add(caller,'type','declaration',f.lineno,typ=typ)
  if len(names[n])==1 and len(n)>3 and n in issue:
   for m in re.finditer(r'\b'+re.escape(n)+r'\(([^()\n]{1,180})\)',issue):
    try:
     c=ast.parse(n+'('+m[1]+')',mode='eval').body;a,w=callshape(c)
     before=issue[max(0,m.start()-240):m.start()].lower()
     if w and not compatible(f,a,w) and re.search(r'\b(should|expect\w*|would like|support|allow|feature request|propos\w*)\b',before):add(caller,'requested','issue',issue.count('\n',0,m.start())+1,n=a,keys=w)
    except errors+(SyntaxError,):pass
  parents={child:t for t in ast.walk(f) for child in ast.iter_child_nodes(t)}
  for c,p in parents.items():
   if not isinstance(c,ast.Call):continue
   k=key(c)
   if not k or caller==k:continue
   if isinstance(c.func,ast.Attribute):
    if not isinstance(c.func.value,ast.Name) or c.func.value.id not in ('self','cls') or '.' not in caller or k.rpartition('.')[0]!=caller.rpartition('.')[0]:continue
   elif '.' in k:continue
   try:
    a,w=callshape(c)
    if compatible(refs[k],a,w):add(k,'bind','caller',c.lineno,n=a,keys=w,caller=caller)
   except errors:pass
   if isinstance(p,ast.Assign) and len(p.targets)==1:
    v=p.targets[0]
    if isinstance(v,(ast.Tuple,ast.List)) and not any(isinstance(x,ast.Starred) for x in v.elts):add(k,'shape','caller',c.lineno,arity=len(v.elts),caller=caller)
   if isinstance(p,ast.Subscript) and p.value is c and isinstance(p.slice,ast.Constant) and type(p.slice.value)==int and p.slice.value>=0:add(k,'index','caller',c.lineno,index=p.slice.value,caller=caller)
 return out
def satisfy(ref,f):
 kind=ref['kind']
 if not f:return None
 if kind=='example':
  v,_=observe(f,ref['args'],ref['kwargs']);return None if v is None else v==ref['expected']
 if kind in ('bind','requested'):return compatible(f,ref['n'],ref['keys'])
 obs=[]
 for t in ast.walk(f):
  if isinstance(t,(ast.Yield,ast.YieldFrom,ast.AsyncFunctionDef,ast.Lambda)) or isinstance(t,ast.FunctionDef) and t!=f:return None
  if not isinstance(t,ast.Return):continue
  n=t.value
  if kind=='type':
   try:obs.append(type(literal(n)).__name__==ref['typ'] if n else False)
   except errors:return None
  elif isinstance(n,(ast.Tuple,ast.List)) and not any(isinstance(x,ast.Starred) for x in n.elts):obs.append(len(n.elts)==ref['arity'] if kind=='shape' else len(n.elts)>ref['index'])
  else:return None
 if obs and all(obs):return True
 if obs and not any(obs):return False
 return None
