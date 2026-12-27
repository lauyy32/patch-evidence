"""Independent accounting: exact trial keys, scoring, candidate files and stability by run."""
from pathlib import Path
import csv,json,hashlib,gzip,subprocess,math,sys,collections
H=Path(__file__).resolve().parent
R=H.parent
def obj(p):return json.loads(p.read_bytes())
def rows(p):
 with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def sha(b):return hashlib.sha256(b).hexdigest()
def traces(f):
 rep=None;data={}
 with gzip.open(f,'rt',encoding='utf8',errors='replace') as z:
  for l in z:
   if l.startswith('REP '):rep=int(l.split()[1]);continue
   if not l.startswith('R\t'):
    assert not l.startswith(('STOP ','BAD\t','TIME\t')),l
    continue
   _,task,arm,id0,mode,value=l.rstrip('\n').split('\t',5)
   assert rep in [0,1]
   k=(task,arm,id0,int(mode),rep)
   assert k not in data,k
   data[k]=value
 return data
def equal(v,w):
 if v==w:return True
 if v[:1]==w[:1]=='F':return math.isclose(float(v[1:]),float(w[1:]),abs_tol=1.e-9,rel_tol=1.e-8)
 return False
def get(t,name,key,table):
 k=t,name,*key
 a=table.get((*k,0))
 if not a or table.get((*k,1))!=a:return
 _,flags,st,s=a.split('\t')
 return flags[1]=='1',st,dict(u.split('=',1) for u in s.split(';') if u)
def reject(x,y):
 if x is None or y is None or x[1]!='ok':return False
 if y[1]!='ok':return y[1].startswith(('exjava.lang.','exjava.io.','exjava.util.','exorg.apache.commons.','excom.google.gson.','exorg.jsoup.','excom.fasterxml.jackson.'))
 return any(not equal(v,y[2][k]) for k,v in x[2].items() if k in y[2])
def audit():
 root=R/'patch_correctness'
 git=lambda *args:subprocess.check_output(['git','-C',str(root),*args]).decode()
 rev='7edb0083a4e54d769c789300aa0a28def694c057'
 assert git('rev-parse','HEAD').strip()==rev
 files=set(git('ls-tree','-r','--name-only',rev+':prapr_src_patches_2.0').splitlines())
 ix=obj(R/'data/index.json');va=obj(R/'data/vault.json');bank=obj(R/'data/bank.json');batches=obj(R/'data/batches.json')
 tasks=[t for b in batches for t in b];assert len(tasks)==len(set(tasks))==68 and set(tasks)==set(ix)==set(bank)
 labels={};counter=collections.Counter()
 assert {f.rsplit('/',1)[0] for f in files if f.endswith('/src.patch') and f.split('/')[0] in {v[0] for v in va.values()}}=={'/'.join(v) for v in va.values()}
 for a,(p,n,m) in va.items():
  t=p+'-'+n
  assert sha((root/f'prapr_bin_patches_2.0/{p}/{n}/pool/{m}.class').read_bytes())==ix[t]['arms'][a]
  labels[a]=int('/'.join([p,n,m,'correct']) in files)
 assert labels==obj(R/'results/labels.json')
 assert len(labels)==422
 print('verified original candidate hashes and public labels',len(labels),sum(labels.values()),flush=True)
 excluded=set((R/'data/exclude.txt').read_text().splitlines())
 order=obj(R/'results/orders.json')
 published={z['arm']:z for z in rows(R.parent/'patch-evidence/amplification/results/decisions.csv')}
 assert set(published)==set(va)
 scores={}
 for i,b in enumerate(batches):
  ctrl=traces(R/f'archive/control{i}.gz')
  blind=traces(R/f'archive/blind{i}.gz')
  counter['control_rows']+=len(ctrl)
  counter['blind_rows']+=len(blind)
  for d in (ctrl,blind):
   assert all(t in b and t+' '+u not in excluded for t,a,u,m,k in d)
  assert len(blind)==2*sum(len(bank[t])*len(ix[t]['arms']) for t in b)
  for t in b:
   ks=[tuple(k) for k in bank[t]];assert len(ks)==len(set(ks))
   ref={k:get(t,'fix',k,ctrl) for k in ks}
   assert all(x and x[1]=='ok' for x in ref.values())
   for a in ix[t]['arms']:
    assert all((t,a,*k,r) in blind for k in ks for r in [0,1])
    obs={k:get(t,a,k,blind) for k in ks}
    counter['unstable']+=sum(x is None for x in obs.values())
    e=published[a];assert int(e['correct'])==labels[a] and e['task']==t
    first=min(sum(m==0 for u,m in ks),6)
    for j in ['Pair','Diff','Diverse','Fresh','Local','NoPrefix','Amplify','Uniform']:
     q=[tuple(k) for k in order[a][j]]
     assert q[:first]==ks[:first] and len(q)==len(set(q))==min(len(ks),first+24)
     for bi,budget in enumerate([0,4,12,24]):
      sub=q[:first+budget]
      hit=[k for k in sub if reject(ref[k],obs[k])]
      assert bool(hit)==bool(int(e[j][bi])),(t,a,j,budget)
      counter['decisions_independent']+=1
      if budget==12:
       counts=scores.setdefault(j,collections.Counter())
       counts['TP' if not labels[a] else 'FP']+=int(bool(hit))
       counts['coverage']+=int(any(obs[k] and obs[k][0] for k in sub))
       counts['slots']+=len(sub)
       counts['unreached_rejection']+=int(bool(hit) and not any(obs[k][0] for k in hit))
       counts['exc_first']+=int(bool(hit) and obs[hit[0]][1]!='ok')
       counts['value_first']+=int(bool(hit) and obs[hit[0]][1]=='ok')
       if j=='Pair':counts['unique_seeds']+=len({u for u,m in sub})
    assert int(e['all'])==int(any(reject(ref[k],obs[k]) for k in ks))
    counter['full_pool_decisions']+=1
  del ctrl,blind
 assert counter['unstable']==539
 print(counter,scores['Pair'],scores['Diff'],scores['Diverse'])
 (H/'independent.json').write_text(json.dumps(dict(counts=counter,main=scores),indent=2))
if __name__=='__main__':audit()
