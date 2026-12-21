"""Map removal of a requested dictionary key to an observable guarded write.
The Django example supplies a client path, not the output value or the winning patch.
"""
from inherited import *
from collect import get,digest
from finite import expr,errors
from induce import name
def guards(tree,issue):
 targets=set(re.findall(r"(?i)\b(?:remove|omit|drop)\s+[\x60'\x22]*([A-Za-z_]\w*)\s*=",issue))
 for fn in funcs(tree).values():
  for block in ast.walk(fn):
   if not (isinstance(block,ast.If) and isinstance(block.test,ast.Name) and len(block.body)>=2):continue
   a,g=block.body[:2]
   if not (isinstance(a,ast.Assign) and len(a.targets)==1 and isinstance(a.targets[0],ast.Name) and isinstance(a.value,ast.Call)):continue
   c=a.value
   if c.keywords or len(c.args)!=1 or not isinstance(c.args[0],ast.Name) or c.args[0].id!=block.test.id:continue
   if not isinstance(g,ast.If) or g.orelse or not isinstance(g.test,ast.Name) or g.test.id!=a.targets[0].id:continue
   if not isinstance(g.body[0],ast.Assign) or not isinstance(g.body[0].value,ast.Dict):continue
   pairs=g.body[0].value
   for key,value in zip(pairs.keys,pairs.values):
    if isinstance(key,ast.Constant) and key.value in targets and isinstance(value,ast.Name) and value.id==g.test.id:
     yield dict(function=fn.name,method=name(c),key=key.value,outer=block.lineno,call=c.lineno,inner=g.lineno,write=g.body[0].lineno,argument=block.test.id,result=g.test.id)
def render(f,arg):
 # A single local string augmentation cannot turn a nonempty ID into an empty ID.
 value,path=observe(f,[arg],{})
 if value is not None:return value
 if not f or not f.args.args:return None
 key=f.args.args[-1].arg
 body=[t for t in f.body if not(isinstance(t,ast.Expr) and isinstance(t.value,ast.Constant))]
 if len(body)!=2 or not isinstance(body[0],ast.If) or body[0].orelse or len(body[0].body)!=1 or not isinstance(body[1],ast.Return):return None
 b=body[0];aug=b.body[0]
 if not (isinstance(aug,ast.AugAssign) and isinstance(aug.op,ast.Add) and isinstance(aug.value,ast.Constant) and type(aug.value.value)==str and ast.unparse(aug.target)==key and ast.unparse(body[1].value)==key):return None
 try:active=expr(b.test,{key:arg})
 except errors:return None
 return norm(arg+aug.value.value if active else arg)
def case(i,file):
 q=read(L/'inputs.json')[i];v=read(L/'predictions.json')[i];p=L/'extra'/i/file
 if not p.exists():
  assert get(('https://raw.githubusercontent.com/'+q['repo']+'/'+q['base']+'/'+file,p))
 tree=ast.parse(p.read_text(encoding='utf8'));src=source(i,v['path']);base=ast.parse(src)
 rows=[]
 for g in guards(tree,q['issue']):
  for cls in classes(base):
   if cls not in q['issue']:continue
   # Require the explicitly named class, not a substring inside a longer identifier.
   if not re.search(r'\b'+re.escape(cls)+r'\b',q['issue']):continue
   k=cls+'.'+g['method']
   if k not in funcs(base):continue
   def evaluate(tr):
    fs=funcs(tr);parents=classes(tr)
    if parents.get(cls)!=classes(base).get(cls):return None
    f=next((fs[n] for n in find(fs,parents,k) if n in fs),None)
    if f is None:return None
    obs=[]
    for arg in [None,'','x','field_1']:
     if not arg:
      obs.append(dict(argument=arg,reached=False));continue
     r=render(f,arg)
     if r is None:return None
     val=ast.literal_eval(r.split(':',1)[1])
     obs.append(dict(argument=arg,reached=True,returned=r,inserts=bool(val)))
    return obs
   def ok(o):return None if not o else not any(t.get('inserts') for t in o)
   old=evaluate(base)
   if ok(old) is not False:continue
   data=[evaluate(ast.parse(apply(src,q['patches'][c['key']]['diff'],v['path'])[0])) for c in v['candidates']]
   rows.append(dict(task=i,target=k,client=file,sha256=digest(p),guard=g,base=old,observations=data,verdict=list(map(ok,data))))
 return rows
def run():
 verify();rows=case('django__django-15061','django/forms/boundfield.py')
 save(L/'client_predictions.json',rows)
 y={(r['task'],int(r['index'])):int(r['resolved']) for r in csv.DictReader((L/'candidates.csv').read_text(encoding='utf8').splitlines())}
 for t in rows:
  pairs=[(j,k) for j,a in enumerate(t['verdict']) for k,b in enumerate(t['verdict']) if a is True and b is False]
  t['right']=sum(y[t['task'],j]>y[t['task'],k] for j,k in pairs)
  t['wrong']=sum(y[t['task'],j]<y[t['task'],k] for j,k in pairs)
  print(t['target'],t['verdict'],t['right'],t['wrong'])
 save(R/'results'/'client.json',rows)
if __name__=='__main__':run()
