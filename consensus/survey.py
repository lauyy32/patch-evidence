"""Reference opportunity ceiling. No held-out output is used to pick its own judges."""
from lib import *
import itertools
def decide(v):
 if len(v)!=3 or None in v:return '?'
 for a in v:
  if v.count(a)>=2:return a
 return '?'
def scan():
 check('pilot')
 import urllib.parse
 sys.path.insert(0,str(Path('cmspec/test').resolve()))
 from normalize import normalize_html
 cases=read('cases.json');f=read('forward.json');r=read('reverse.json')
 def norm(d,x):
  if x is None:return None
  return txt(normalize_html(x) if d=='markdown' else x)
 mat=[];stats=[]
 for d,ns in refs.items():
  raw=cases[d];signals=[];n=len(raw)
  for i,b in enumerate(raw):
   valid={txt(y) for y in b['ok']}
   symbols={}
   v=[]
   for name in ns:
    a=f[name][i];z=r[name][n-i-1]
    res=norm(d,a) if a==z else None
    v.append(None if res==None else 'T' if res in valid else symbols.setdefault(res,str(len(symbols))))
   signals.append(v)
  for j,name in enumerate(ns):
   stats.append(dict(domain=d,engine=name,n=n,hit=sum(v[j]=='T' for v in signals),unknown=sum(v[j]==None for v in signals),unstable=sum(f[name][i]!=r[name][n-1-i] for i in range(n))))
  for fold in range(5):
   train=[v for b,v in zip(raw,signals) if b['fold']!=fold]
   scores=[sum(v[j]=='T' for v in train)/len(train) for j in range(len(ns))]
   top=sorted(range(len(ns)),key=lambda j:(-scores[j],ns[j]))[:3]
   for i,(b,v) in enumerate(zip(raw,signals)):
    if b['fold']!=fold:continue
    panel=[v[j] for j in top]
    # Keep each different valid output separate for voting on tasks allowing several values.
    orig=[norm(d,f[ns[j]][i]) if v[j]!=None else None for j in top]
    chosen=decide(orig)
    vote='?' if chosen=='?' else 'T' if chosen in {txt(y) for y in b['ok']} else 'F'
    same=int(vote=='F' and len(set(orig))==1)
    mat.append(dict(domain=d,ix=i,id=b['id'],topic=b['topic'],fold=fold,judges=''.join(map(str,top)),floor=min(scores[j] for j in top),answers=''.join(a or '?' for a in v),vote=vote,shared=same,alternative=int('T' in [v[j] for j in range(len(ns)) if j not in top]),raw=''.join('?' if a==None else 'T' if a=='T' else 'F' for a in panel)))
 write('matrix.csv',mat);write('strength.csv',stats)
def roll():
 results=[]
 for d in refs:
  part=[z for z in rows('matrix.csv') if z['domain']==d]
  for threshold in [0,0.8,0.9,0.95,0.99]:
   a=[z for z in part if float(z['floor'])>=threshold]
   shared=[z for z in a if int(z['shared'])]
   results.append(dict(domain=d,threshold=threshold,total=len(part),qualified=len(a),abstain=sum(z['vote']=='?' for z in a),
    wrong=sum(z['vote']=='F' for z in a),allFail=sum(z['raw']=='FFF' for z in a),shared=len(shared),groups=len({z['topic'] for z in shared}),
    alternative=sum(int(z['alternative']) for z in shared),bestWrong=sum(z['raw'][0]=='F' for z in a)))
 write('ceiling.csv',results)
 for z in results:
  if z['threshold'] in (0,0.9):print(*z.values())
if __name__=='__main__':scan();roll()
