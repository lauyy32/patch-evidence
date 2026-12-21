"""Exploratory, after outcomes. Mine single-argument absence contracts along a unique base chain."""
import ast, re, csv,collections
from synthesis import funcs,observe,norm,source,apply,read,L,R,save,changed
from freeze import verify
def classes(tree):
 return {c.name:tuple(ast.unparse(a) for a in c.bases) for c in tree.body if isinstance(c,ast.ClassDef)}
def find(fs,bases,k):
 seen=set()
 while k not in seen:
  seen.add(k);yield k
  cls,_,method=k.rpartition('.')
  if not cls or len(bases.get(cls,()))!=1:break
  k=bases[cls][0]+'.'+method
def contract(f):
 args=[a.arg for a in f.args.posonlyargs+f.args.args if a.arg not in ('self','cls')]
 if len(args)!=1 or f.args.vararg or f.args.kwarg or f.args.kwonlyargs:return
 key=args[0].strip('_').lower()
 if not key:return
 doc=' '.join((ast.get_docstring(f) or '').split())
 pattern=r'\breturns?\s+(None|True|False|0)\s+(?:if|when)\s+(?:no\s+'+re.escape(key)+r'\s+(?:is\s+)?(?:available|given|provided|supplied|present)|'+re.escape(args[0])+r'\s+is\s+None)\b'
 z=re.search(pattern,doc,re.I)
 if z:
  expected=norm({'none':None,'true':True,'false':False,'0':0}[z[1].lower()])
  if observe(f,[None],{})[0]==expected:return expected,z[0]
def mine(tree):
 fs=funcs(tree);b=classes(tree);out=[]
 for k in fs:
  for owner in find(fs,b,k):
   if owner not in fs:continue
   spec=contract(fs[owner])
   if spec:
    out.append((k,owner,fs[owner].lineno,*spec));break
   if ast.get_docstring(fs[owner]):break
 return out
def run():
 verify();d=read(L/'inputs.json');z=read(L/'predictions.json')
 out=[];held={r['task'] for r in csv.DictReader((L/'candidates.csv').read_text(encoding='utf8').splitlines())}
 for i in sorted(held):
  v=z[i];src=source(i,v['path']);tree=ast.parse(src);specs=mine(tree)
  if not specs:continue
  base=funcs(tree);b=classes(tree)
  candidates=[]
  for c in v['candidates']:
   tr=ast.parse(apply(src,d[i]['patches'][c['key']]['diff'],v['path'])[0]);fs=funcs(tr)
   candidates.append((fs,classes(tr),changed(fs,base)))
  for k,owner,line,expected,quote in specs:
   if not any(k in delta for fs,_,delta in candidates):continue
   raw=[];verdict=[]
   for fs,parents,delta in candidates:
    segment=list(find(base,b,k))
    owner_chain=segment[:segment.index(owner)+1]
    stable=all(parents.get(t.rpartition('.')[0])==b.get(t.rpartition('.')[0]) for t in owner_chain)
    f=next((fs[t] for t in owner_chain if t in fs),None)
    a=observe(f,[None],{})[0] if stable and f else None
    raw.append(a);verdict.append(None if a is None else a==expected)
   out.append(dict(task=i,method=k,source=owner,line=line,quote=quote,expected=expected,input=None,observed=raw,verdict=verdict))
 # Only after observations have been fixed, compare the directional subset with outcomes.
 save(L/'doc_predictions.json',out)
 y={(r['task'],int(r['index'])):int(r['resolved']) for r in csv.DictReader((L/'candidates.csv').read_text(encoding='utf8').splitlines())}
 for t in out:
  diffs=[(j,k) for j,a in enumerate(t['verdict']) for k,bad in enumerate(t['verdict']) if a is True and bad is False]
  t['opposite']=len(diffs);t['right']=sum(y[t['task'],j]>y[t['task'],k] for j,k in diffs);t['wrong']=sum(y[t['task'],j]<y[t['task'],k] for j,k in diffs)
  print(t)
 save(R/'results'/'inherited.json',out)
if __name__=='__main__':run()
