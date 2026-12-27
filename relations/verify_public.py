"""Offline public audit. Run with Python 3.10+ and assertions enabled."""
from pathlib import Path
import csv,json,hashlib,collections,random
root=Path(__file__).resolve().parent
def table(name):
 with (root/'results'/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def audit():
 assert __debug__
 for name in ('protocol','prediction','confirmation'):
  for f,h in json.loads((root/(name+'.lock')).read_bytes()).items():
   p=root/f
   if p.exists():assert digest(p)==h,f
 data=table('decisions');design={r['task']:r for r in table('design')}
 sig={r['arm']:r for r in table('signals')}
 proof={r['id']:r for r in table('witnesses')}
 assert len(data)==len(sig)==255 and len(design)==50
 assert {r['arm'] for r in data}==set(sig)
 assert collections.Counter(r['task'] for r in data)=={t:int(r['candidates']) for t,r in design.items()}
 keys=list(data[0]);names=keys[keys.index('Guide'):keys.index('proof_ids')]
 cells=[(m,n) for m in names for n in ([-1] if m.startswith('Full') else [0,4,12,24])]
 assert len(cells)==54
 used=set();groups=collections.defaultdict(list)
 for r in data:
  t=r['task'];a=r['arm'];s=sig[a];y=int(r['correct']);assert y in (0,1)
  assert a=='v'+hashlib.sha256((t+'/'+r['mutant']).encode()).hexdigest()[:14]
  assert s['task']==t and s['bank']==design[t]['bank']
  assert int(r['changed12'])<=int(s['divert'])<=int(s['trigger'])
  ids=r['proof_ids'].split('.');flags=''.join(r[m] for m in names)
  assert len(ids)==len(flags)==len(cells)
  for (m,n),flag,i in zip(cells,flags,ids):
   z=int(flag);assert z==int(bool(i))
   if i:
    used.add(i);p=proof[i];assert p['task']==t and p['arm']==a and p['reason']
   size=int(s['bank']);q=size if n==-1 else min(size,int(s['head'])+n)
   val=[1,y,z*(1-y),z*y,int(proof[i]['repeat']) if i else 0,q]
   for scope in ['all',t.split('-')[0]]:groups[scope,m,n].append(val)
 assert used==set(proof)
 for r in table('summary'):
  pred=[sum(g) for g in zip(*groups.pop((r['scope'],r['method'],int(r['n']))))]
  assert pred==[int(r[k]) for k in 'size correct tp fp replicated slots'.split()],r
 assert not groups
 for r in table('comparisons'):
  j=[0,4,12,24].index(int(r['n']));g=collections.defaultdict(list)
  for row in data:
   g[row['task']].append((int(row['Guide'][j])-int(row[r['baseline']][j]))*(1-2*int(row['correct'])))
  v=[sum(g[t]) for t in sorted(g)];d=[len(g[t]) for t in sorted(g)]
  win=sum(i>0 for x in g.values() for i in x);loss=sum(i<0 for x in g.values() for i in x)
  assert [win,loss,sum(v),sum(x>0 for x in v),sum(x<0 for x in v),sum(v)-max(v),sum(v)-min(v)]==[int(r[k]) for k in 'win loss net defects_up defects_down leave_min leave_max'.split()]
  assert abs(sum(x/y for x,y in zip(v,d))/50-float(r['macro']))<1e-12
  lo=hi=0
  if any(v):
   rng=random.Random(14027);draws=[]
   for _ in range(10000):
    ids=rng.choices(range(50),k=50)
    draws.append(sum(v[i] for i in ids)/sum(d[i] for i in ids))
   draws.sort();lo,hi=draws[249],draws[9749]
  assert (lo,hi)==(float(r['low']),float(r['high']))
 assert len(table('comparisons'))==48
 cov={r['arm']:r for r in table('coverage')}
 assert set(cov)==set(sig)
 examples=collections.Counter((r['arm'],r['kind']) for r in table('examples'))
 for r in data:
  a=r['arm'];c=cov[a]
  assert r['FullRule']==r['FullDiff']==c['full_rule'] # historical dispatch bug
  for key,kind in [('rules','rule'),('direct','direct'),('law_violations','law')]:
   assert int(c[key])==examples[a,kind]
  assert int(c['full_direct'])==int(int(c['direct'])>0)
  for k in names[:-2]:
   cap=c['full_direct'] if k in ('DirectOff','DirectGuide','Diverse','Diff') else c['full_rule']
   assert max(r[k])<=cap and sorted(r[k])==list(r[k])
 left=[r for r in data if r['correct']=='0' and r['Off'][2]=='0' and r['FullRule']=='1']
 assert len(left)==3 and sum(int(r['changed12']) for r in left)==1
 std=table('standard')
 assert len(std)==162 and all(r['jaxp']==('true' if int(r['expected']) else 'false') for r in std)
 assert len({r['expr_json'] for r in std})==26
 assert len({r['expr_json'] for r in std if r['arm']=='fix' and r['agrees']=='0'})==2
 print('Corrected direct ceiling:',sum(int(x['full_direct']) for x in cov.values()),'rule headroom over Off@12:',len(left))
 print('PASS: 255 candidates x 54 decisions, 216 summaries, 48 paired comparisons,',len(used),'witnesses')
if __name__=='__main__':audit()
