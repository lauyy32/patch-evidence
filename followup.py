"""Post-outcome error analysis. Expand tuple write targets without changing any pre-registered file."""
import ast
from score import *
from routes import effects
from patches import apply,source
from induce import funcs
def expand(fn):
 # A tuple assignment with a literal tuple RHS can be paired slot by slot for graph construction.
 class Slots(ast.NodeTransformer):
  def visit_Assign(self,node):
   if len(node.targets)==1 and isinstance(node.targets[0],(ast.Tuple,ast.List)) and isinstance(node.value,(ast.Tuple,ast.List)) and len(node.targets[0].elts)==len(node.value.elts) and not any(isinstance(t,ast.Starred) for t in node.targets[0].elts+node.value.elts):
    return [ast.copy_location(ast.Assign(targets=[x],value=y),node) for x,y in zip(node.targets[0].elts,node.value.elts)]
   return node
 return Slots().visit(fn)
def run():
 verify();d=read(L/'inputs.json');z=read(L/'predictions.json');m=collections.defaultdict(list)
 with (L/'candidates.csv').open(encoding='utf8') as h:
  for c in csv.DictReader(h):m[c['task']].append(c)
 records=[];report=collections.defaultdict(list);extra=collections.Counter()
 for i,cs in m.items():
  v=z[i];pr=[int(c['calibration']) for c in cs];y=[int(c['resolved']) for c in cs]
  groups=collections.defaultdict(list)
  for e in v['evidence']:
   if e['family'] in ('anchored','route'):groups[e['function']].append(e)
  if groups:
   f=v['path'];s=source(i,f)
   for j,c in enumerate(cs):
    t=apply(s,d[i]['patches'][c['sha256']]['diff'],f)[0];fs=funcs(ast.parse(t))
    for k,es in groups.items():
     if k not in fs:continue
     post=effects(expand(fs[k]))
     for e in es:
      key=e['ref']['term'];a=key in post
      if e['verdict'][j]!=a:
       records.append(dict(task=i,idx=j,function=k,term=key,family=e['family'],prior=e['verdict'][j],updated=a));e['verdict'][j]=a
  pairs,p=plan(i,v,pr)
  for model in ('evidence','route'):
   a=p[model]['pool'];b=p['prior']['pool']
   report[model].append(dict(repo=v['repo'],score=float(mean(y[k] for k in a)),base=float(mean(y[k] for k in b)),units=1,half=int(sha(i.encode()),16)%2,changes=int(a!=b),active=int(any(p[model]['v'])),hits=0,misses=0))
 for model,r in report.items():
  q=summarize(r);print(model,q)
 save(R/'results'/'tuple_diagnostic.json',dict(amendments=records,aggregates={k:{f:x for f,x in summarize(r).items() if f not in ['hits','misses']} for k,r in report.items()}))
if __name__=='__main__':run()
