from execute import *
import math
def traces(task,stage):
 f=output(task,stage)
 groups=collections.defaultdict(dict);targets={};counts=collections.Counter()
 for line in gzip.decompress(f.read_bytes()).decode(errors='replace').splitlines():
  if line.startswith('REP '):rep=int(line[-1])
  if line.startswith('TARGET '):
   _,a,name=line.split();assert targets.setdefault(a,name)==name
  if line.startswith(('BAD ','STOP ','TIME ')):counts[line.split()[0]]+=1
  if not line.startswith('R\t'):continue
  _,a,u,m,change,status,checks,visited,vals=line.split('\t')
  k=(u,int(m)); pair=groups[a].setdefault(k,{})
  assert rep not in pair
  pair[rep]=(status,tuple(filter(None,checks.split(','))),frozenset(filter(None,visited.split(','))),dict(x.split('=',1) for x in vals.split(';') if x))
  counts['rows']+=1
 out={}
 for a,g in groups.items():
  out[a]={}
  for k,pair in g.items():
   if len(pair)!=2:counts['incomplete']+=1
   elif pair[0]!=pair[1]:counts['unstable']+=1
   else:out[a][k]=pair[0]
 return out,targets,dict(counts)
def ok(x):return x and x[0]=='ok'
def valid(x):return x and (x[0] in ('ok','assert') or x[0].startswith(('exjava.lang.','exjava.io.','exjava.util.','excom.fasterxml.jackson.','exorg.apache.commons.jxpath.')))
def near(a,b):
 return a==b or (a.startswith('F') and b.startswith('F') and math.isclose(float(a[1:]),float(b[1:]),rel_tol=1e-8,abs_tol=1e-9))
def diff(f,x):
 if not valid(x):return False
 return not ok(x) or any(not near(f[3][i],x[3][i]) for i in f[3].keys()&x[3].keys())
def family(m):
 return (0,1,2,2,3,4,3,5,6,7,5,7,1,1,4)[m]
def assertions(v):return tuple(c for c in v[1] if '.assert' in c)
def make():
 banks={};report=[];logs={};contracts=[]
 for t in read(W/'index.json'):
  if not output(t,'control').exists():continue
  group,_,logs[t]=traces(t,'control');f=group.get('fix',{});b=group.get('bug',{})
  bank=sorted(k for k,v in f.items() if ok(v) and ok(f.get((k[0],0))))
  banks[t]=bank
  rules=learn(f,b,bank)
  for (u,m),(checks,laws,support) in rules.items():
   if m and (checks or laws):contracts.append(dict(task=t,seed=u,mode=m,sites='|'.join(checks),other_modes=' '.join(map(str,support)),laws='|'.join(a+'='+v for a,v in laws.items())))
  report.append(dict(task=t,candidates=len(read(W/'index.json')[t]['arms']),seeds=sum(m==0 for u,m in bank),bank=len(bank),dev=sum(u.startswith('dev') for u,m in bank),entered=sum(bool(f[k][2]) for k in bank),diff=sum(diff(f[k],b.get(k)) for k in bank),assertions=sum(bool(v[0]) for k,v in rules.items() if k[1]),laws=sum(bool(v[1]) for k,v in rules.items() if k[1]),floats=sum(z.startswith('F') for k in bank if not k[1] for z in f[k][3].values())))
 save(W/'bank.json',banks);save(O/'control-qc.json',logs);write(O/'design.csv',report);write(O/'properties.csv',contracts)
 print(len(report),{k:sum(r[k] for r in report) for k in report[0] if k!='task'})
 print('empty',[r['task'] for r in report if not r['bank']],'contract tasks',sum(bool(r['assertions']) for r in report))
def learn(f,b,bank):
 # Infer site preservation under non-identical intervention families.
 # For an equality law, require corroboration by the pre-fix implementation.
 groups=collections.defaultdict(list);out={}
 for u,m in bank:groups[u].append(m)
 support_by_method=collections.defaultdict(set)
 for u,m in bank:
  if not m:continue
  for key,value in f[u,m][3].items():
   if all(ok(g.get((u,j))) and key in g[u,j][3] and near(g[u,0][3].get(key,'?'),g[u,j][3][key]) for g in (f,b) for j in (0,m)):
    support_by_method[family(m),key.split('.',1)[1]].add(u)
 for u,modes in groups.items():
  before=f[u,0];orig=assertions(before)
  for m in modes:
   y=f[u,m];checks=orig if orig and orig==assertions(y) else ()
   support=[j for j in modes if j and j!=m and assertions(f[u,j])==orig]
   if m and len({family(j) for j in support})<2:checks=()
   laws={}
   if m and ok(b.get((u,0))) and ok(b.get((u,m))):
    for key,initial in before[3].items():
     def same(g,j):
      a=g.get((u,0));v=g.get((u,j))
      return ok(a) and ok(v) and key in a[3] and key in v[3] and near(a[3][key],v[3][key])
     train=[j for j in modes if j and j!=m and same(f,j) and same(b,j)]
     others=support_by_method[family(m),key.split('.',1)[1]]-{u}
     if others and len({family(j) for j in train})>=2 and same(f,m) and same(b,m):
      laws[key]=min(others)
   out[u,m]=(checks,laws,support)
 return out
if __name__=='__main__':make()
