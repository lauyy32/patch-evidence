"""Finite, bounded evaluation over literal inputs. No eval, exec or repository imports."""
import ast,itertools,operator,inspect
class Unknown(Exception):pass
def need(b):
 if not b:raise Unknown()
def bounded(v,depth=0):
 need(depth<6 and type(v) in (tuple,list,dict,int,str,float,bool,type(None)))
 if type(v) in (tuple,list,dict):
  need(len(v)<=12)
  for a in v:bounded(a,depth+1)
  if type(v)==dict:
   for a in v.values():bounded(a,depth+1)
 if type(v)==int:need(abs(v)<10**10)
 if type(v)==str:need(len(v)<180)
 need(len(repr(v))<500)
 return v
def literal(n):
 need(sum(1 for _ in ast.walk(n))<50)
 return bounded(ast.literal_eval(n))
def norm(v):
 bounded(v);return type(v).__name__+':'+repr(v)
def expr(n,d,depth=0):
 need(depth<20)
 e=lambda x:expr(x,d,depth+1)
 if isinstance(n,ast.Name):return d[n.id]
 if isinstance(n,ast.Constant):return bounded(n.value)
 if isinstance(n,ast.Attribute) and ast.unparse(n) in d:return d[ast.unparse(n)]
 if isinstance(n,(ast.List,ast.Tuple)):
  need(len(n.elts)<=10);return bounded((list if isinstance(n,ast.List) else tuple)(e(v) for v in n.elts))
 if isinstance(n,ast.Dict):return bounded({e(k):e(v) for k,v in zip(n.keys,n.values)})
 if isinstance(n,ast.IfExp):return e(n.body if e(n.test) else n.orelse)
 if isinstance(n,ast.Subscript):
  if isinstance(n.slice,ast.Slice):
   s=n.slice;x=e(n.value);return bounded(x[slice(*(e(t) if t else None for t in (s.lower,s.upper,s.step)))])
  return bounded(e(n.value)[e(n.slice)])
 if isinstance(n,ast.Compare) and len(n.ops)==1:
  x=e(n.left);y=e(n.comparators[0])
  if isinstance(n.ops[0],(ast.Is,ast.IsNot)):need(y is None or type(y)==bool)
  return {ast.Eq:operator.eq,ast.NotEq:operator.ne,ast.Lt:operator.lt,ast.Gt:operator.gt,ast.LtE:operator.le,ast.GtE:operator.ge,ast.Is:operator.is_,ast.IsNot:operator.is_not,ast.In:lambda a,b:a in b,ast.NotIn:lambda a,b:a not in b}[type(n.ops[0])](x,y)
 if isinstance(n,ast.BoolOp):
  for t in n.values:
   v=e(t)
   if bool(v)==isinstance(n.op,ast.Or):return v
  return v
 if isinstance(n,ast.UnaryOp):return bounded({ast.Not:operator.not_,ast.USub:operator.neg,ast.UAdd:operator.pos}[type(n.op)](e(n.operand)))
 if isinstance(n,ast.BinOp):
  a,b=e(n.left),e(n.right)
  if isinstance(n.op,ast.Mult):need(type(a) in (int,float) and type(b) in (int,float))
  if isinstance(n.op,ast.Mod):need(type(a) in (int,float))
  return bounded({ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.FloorDiv:operator.floordiv,ast.Mod:operator.mod}[type(n.op)](a,b))
 if isinstance(n,ast.Call) and not n.keywords:
  name=ast.unparse(n.func)
  if name=='isinstance':
   t={'str':str,'list':list,'tuple':tuple,'dict':dict,'int':int,'bool':bool,'float':float}
   return isinstance(e(n.args[0]),t[ast.unparse(n.args[1])])
  if name in ('len','bool','str','int','list','tuple','min','max','abs','sorted'):
   return bounded({'len':len,'bool':bool,'str':str,'int':int,'list':list,'tuple':tuple,'min':min,'max':max,'abs':abs,'sorted':sorted}[name](*map(e,n.args)))
  if isinstance(n.func,ast.Attribute):
   a=e(n.func.value);k=n.func.attr;args=list(map(e,n.args))
   if type(a)==str and k in ('lower','upper','rstrip','lstrip','strip','endswith','startswith','split','rsplit','replace','join'):
    if k=='join':need(len(args)==1 and isinstance(args[0],(list,tuple)))
    return bounded(getattr(a,k)(*args))
   if type(a)==dict and k=='get':return bounded(a.get(*args))
 raise Unknown
errors=(Unknown,IndexError,TypeError,KeyError,ValueError,ZeroDivisionError,OverflowError,AttributeError,RecursionError)
def body(stmts,d,path):
 for n in stmts:
  if isinstance(n,ast.Expr) and isinstance(n.value,ast.Constant) or isinstance(n,ast.Pass):continue
  if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
   d[n.targets[0].id]=expr(n.value,d);continue
  if isinstance(n,ast.If):
   flag=bool(expr(n.test,d));path.append([n.lineno,flag])
   ok,v=body(n.body if flag else n.orelse,d,path)
   if ok:return True,v
   continue
  if isinstance(n,ast.Return):
   path.append(n.lineno);return True,expr(n.value,d) if n.value else None
  raise Unknown()
 return False,None
P=inspect.Parameter
def sig(f):
 a=f.args;args=a.posonlyargs+a.args;names=[t.id for t in f.decorator_list if isinstance(t,ast.Name)]
 ps=[]
 for j,(arg,default) in enumerate(zip(args,[None]*(len(args)-len(a.defaults))+a.defaults)):
  if not j and arg.arg in ('self','cls') and 'staticmethod' not in names:continue
  ps.append(P(arg.arg,P.POSITIONAL_ONLY if j<len(a.posonlyargs) else P.POSITIONAL_OR_KEYWORD,default=default if default is not None else P.empty))
 if a.vararg:ps.append(P(a.vararg.arg,P.VAR_POSITIONAL))
 for arg,default in zip(a.kwonlyargs,a.kw_defaults):ps.append(P(arg.arg,P.KEYWORD_ONLY,default=default if default is not None else P.empty))
 if a.kwarg:ps.append(P(a.kwarg.arg,P.VAR_KEYWORD))
 return inspect.Signature(ps)
def observe(f,args,kwargs):
 try:
  need(f is not None and all(ast.unparse(x) in ('staticmethod','classmethod','property') for x in f.decorator_list))
  a=sig(f).bind(*args,**kwargs);a.apply_defaults()
  d={k:literal(v) if isinstance(v,ast.AST) else v for k,v in a.arguments.items()}
  path=[];ok,v=body(f.body,d,path);need(ok)
  return norm(v),path
 except errors:return None,[]
def frontier(fs,cap=32):
 # Disagreement inputs come from guard boundaries, never from a test outcome.
 domain=[None,False,0,1,-1,'','a',[],[1],(),(1,),{}]
 extras=[];names=[];counts=set()
 for f in fs:
  if f is None:continue
  try:p=list(sig(f).parameters.values())
  except errors:continue
  pos=[x for x in p if x.kind in (P.POSITIONAL_ONLY,P.POSITIONAL_OR_KEYWORD)]
  n=sum(x.default==P.empty for x in pos)
  if n<=4:counts.add(n)
  if len(pos)<=4:counts.add(len(pos))
  for k in pos:
   if k.default!=P.empty:
    try:extras.append(literal(k.default))
    except errors:pass
  for n in ast.walk(f):
   if not isinstance(n,ast.Compare):continue
   for t in n.comparators:
    if isinstance(t,ast.Constant) and type(t.value)==int:extras.extend([t.value,t.value-1,t.value+1])
    if isinstance(t,ast.Constant) and type(t.value)==str and len(t.value)<40:extras.append(t.value)
 seen=set();counts=sorted(counts)
 for v in [None]+extras[:8]+domain:
  for n in counts:
   for j in range(max(1,n)):
    args=[0]*n
    if n:args[j]=v
    if repr(args) in seen:continue
    yield args,{}
    seen.add(repr(args))
    if len(seen)>=cap:return
