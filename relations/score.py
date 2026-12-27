"""Reveal archival labels only after prediction and witness reruns are frozen."""
from predict import *
from freeze import check
def confirmed():
 banks=read(W/'bank.json');out={};qc={}
 for t,plan in read(O/'confirm.json').items():
  f0=traces(t,'control')[0];f=f0['fix'];rules=learn(f,f0['bug'],list(map(tuple,banks[t])))
  g,tg,qc[t]=traces(t,'confirm')
  for a,seq in plan.items():
   for name in ('Guide','Diff'):
    out[a,name]=set(hits(name,list(map(tuple,seq)),f,g.get(a,{}),tg.get(a,''),rules))
 save(O/'confirm-qc.json',qc)
 return out
def stats(records):
 tables={};summary=[];comp=[]
 for r in records:tables.setdefault((r['method'],int(r['n'])),{})[r['arm']]=r
 def count(part,scope,name,n):
  yy=[int(r['correct']) for r in part];tp=fp=conf=0
  for y,r in zip(yy,part):
   flag=int(r['reject']);fp+=flag*y;tp+=flag*(1-y);conf+=int(r['repeat'])
  return dict(scope=scope,method=name,n=n,size=len(part),correct=sum(yy),tp=tp,fp=fp,replicated=conf,slots=sum(int(r['slots']) for r in part))
 for (name,n),g in tables.items():
  assert len(g)==255
  for p in ['all',*projects]:
   summary.append(count([r for r in g.values() if p=='all' or r['task'].startswith(p+'-')],p,name,n))
 for n in budgets:
  ref=tables['Guide',n]
  for name in methods:
   if name=='Guide':continue
   other=tables[name,n];win=loss=0;groups=collections.defaultdict(list)
   for a,r in sorted(ref.items()):
    b=other[a];assert r['slots']==b['slots']
    net=(int(r['reject'])-int(b['reject']))*(1-2*int(r['correct']))
    win+=net>0;loss+=net<0;groups[r['task']].append(net)
   den=[len(groups[t]) for t in sorted(groups)];vals=[sum(groups[t]) for t in sorted(groups)]
   lo=hi=0
   if any(vals):
    rng=random.Random(14027);draws=[]
    for _ in range(10000):
     ids=rng.choices(range(len(den)),k=len(den))
     draws.append(sum(vals[i] for i in ids)/sum(den[i] for i in ids))
    draws.sort();lo,hi=draws[249],draws[9749]
   comp.append(dict(baseline=name,n=n,win=win,loss=loss,net=win-loss,low=lo,high=hi,
                    defects_up=sum(v>0 for v in vals),defects_down=sum(v<0 for v in vals),
                    macro=sum(x/d for x,d in zip(vals,den))/len(vals),
                    leave_min=sum(vals)-max(vals),leave_max=sum(vals)-min(vals)))
 return summary,comp
def main():
 for stage in ['protocol','prediction','confirmation']:check(stage)
 proof=confirmed()
 rev='7edb0083a4e54d769c789300aa0a28def694c057'
 assert git(str(repo),'rev-parse','HEAD').decode().strip()==rev
 files=set(git(str(repo),'ls-tree','-r','--name-only',rev+':prapr_src_patches_2.0').decode().splitlines())
 vault=read(W/'vault.json');lab={a:int('/'.join(v)+'/correct' in files) for a,v in vault.items()}
 records=rows(O/'predictions.csv')
 for r in records:
  a=r['arm'];r['correct']=lab[a];r['mutant']=vault[a][2]
  name='Diff' if r['reason']=='diff' else 'Guide'
  r['repeat']=int(((r['seed'],int(r['mode'])),r['reason']) in proof.get((a,name),set()))
 summary,comp=stats(records)
 write(O/'verdicts.csv',records);write(O/'summary.csv',summary);write(O/'comparisons.csv',comp)
 rand=rows(O/'rand.csv');out=[]
 for j in range(30):
  g=[r for r in rand if int(r['j'])==j];assert len(g)==255
  for typ in ['rule','direct']:
   out.append(dict(run=j,oracle=typ,tp=sum(int(r[typ])*(1-lab[r['arm']]) for r in g),fp=sum(int(r[typ])*lab[r['arm']] for r in g)))
 write(O/'random.csv',out)
 for r in summary:
  if r['scope']=='all' and r['n'] in [12,-1]:print(r)
if __name__=='__main__':main()
